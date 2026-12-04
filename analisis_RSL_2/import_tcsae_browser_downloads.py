"""Import supervised public TCSAE browser downloads into an auditable run."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from difflib import SequenceMatcher
from pathlib import Path

from retrieve_openalex_full_text import FIELDS, ROOT, valid_pdf
from validate_local_full_text import first_pages_text, pdf_pages, title_coverage


DEFAULT_QUEUE = ROOT / "full_text/queue_runs/tcsae_20261001_all_missing/pdf_retrieval_log.csv"
DEFAULT_DOWNLOADS = ROOT.parent / ".playwright-mcp"
DEFAULT_OUTPUT = ROOT / "full_text/retrieval_runs/retrieve_20261001_tcsae_interactive_import_v2"


def normalized(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).casefold()
    return "".join(re.findall(r"[\w]+", value))


def chinese_title(value: str) -> str:
    matches = re.findall(r"\[([^]]*[\u3400-\u9fff][^]]*)\]", value)
    return matches[-1] if matches else value


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(queue: Path, downloads: Path, output: Path, threshold: float) -> dict[str, object]:
    with queue.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    files = [path for path in downloads.glob("*.pdf") if valid_pdf(path.read_bytes())]
    texts = {path: first_pages_text(path, pdf_pages(path)) for path in files}
    output.mkdir(parents=True, exist_ok=False)
    (output / "pdfs").mkdir()
    used: set[Path] = set()
    results = []
    for row in rows:
        expected = normalized(chinese_title(row["title"]))
        ranked = []
        for path in files:
            if path in used:
                continue
            filename_score = SequenceMatcher(None, expected, normalized(path.stem)).ratio()
            text_score = title_coverage(row["title"].split("; [", 1)[0], texts[path])
            ranked.append((max(filename_score, text_score), filename_score, text_score, path))
        ranked.sort(reverse=True)
        record = {field: "" for field in FIELDS}
        record.update(
            canonical_id=row["canonical_id"], doi=row["doi"], title=row["title"],
            source="tcsae_supervised_official_browser", candidate_url=row["candidate_url"],
            version="publishedVersion",
            attempted_at_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        )
        if not ranked or ranked[0][0] < threshold:
            record.update(status="browser_no_download",
                          notes="No structurally valid supervised browser download matched the Chinese title.")
            results.append(record)
            continue
        score, filename_score, text_score, source = ranked[0]
        used.add(source)
        target = output / "pdfs" / f"{row['canonical_id']}.pdf"
        shutil.copy2(source, target)
        data = target.read_bytes()
        record.update(
            status="retrieved_pending_bibliographic_validation", final_url=row["candidate_url"],
            content_type="application/pdf", file_path=str(target.relative_to(ROOT)),
            size_bytes=str(len(data)), sha256=hashlib.sha256(data).hexdigest(),
            notes=("Imported from a supervised official-browser download; "
                   f"filename_similarity={filename_score:.4f}; English_title_coverage={text_score:.4f}."),
        )
        results.append(record)
    log = output / "pdf_retrieval_log.csv"
    with log.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, FIELDS)
        writer.writeheader()
        writer.writerows(results)
    manifest = {
        "run_id": output.name, "completed_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "queue_sha256": sha256(queue), "valid_downloads_examined": len(files),
        "status_counts": dict(sorted(Counter(row["status"] for row in results).items())),
        "log_sha256": sha256(log),
        "method": "Supervised download from each official TCSAE article page and Unicode title matching",
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--queue", type=Path, default=DEFAULT_QUEUE)
    parser.add_argument("--downloads", type=Path, default=DEFAULT_DOWNLOADS)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--threshold", type=float, default=0.72)
    args = parser.parse_args()
    if not 0 <= args.threshold <= 1:
        parser.error("threshold must be between 0 and 1")
    rooted = lambda path: path if path.is_absolute() else ROOT / path
    print(json.dumps(run(rooted(args.queue), args.downloads, rooted(args.output_dir),
                         args.threshold), ensure_ascii=False))


if __name__ == "__main__":
    main()
