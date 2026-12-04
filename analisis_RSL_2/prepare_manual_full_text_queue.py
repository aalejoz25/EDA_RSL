"""Prepare auditable Zotero and manual-retrieval queues for missing full text."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote_plus


ROOT = Path(__file__).resolve().parent
DEFAULT_CORPUS = ROOT / "enrichment_runs/enrich_20260916_v22_candidate_sjr2025/enriched_records.csv"
DEFAULT_MISSING = (
    ROOT / "full_text" / "missing_reports" / "missing_20261005_after_institutional_retries"
    / "missing_references_by_database.csv"
)
DEFAULT_OUTPUT = ROOT / "full_text" / "manual_runs" / "manual_20261005_after_repository_aggregators"
FIELDS = (
    "canonical_id", "doi", "title", "year", "authors", "source_title",
    "publisher_platform", "priority", "suggested_routes", "scholar_title_search",
    "library_request_key", "author_request_status",
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def routes(platform: str, doi: str) -> tuple[str, str]:
    if platform == "IEEE Xplore":
        return "1", "manual_pdf_review; institutional_single_retry; interlibrary_loan"
    if platform == "Elsevier / ScienceDirect":
        return "1", "repository_manual_review; institutional_single_retry; interlibrary_loan; author_request"
    if not doi:
        return "1", "zotero_find_available_pdf; exact_title_search; conference_or_book_catalog; author_request"
    if platform in {"Wiley", "Hindawi / Wiley", "Springer Nature", "ASABE", "ISHS / Acta Horticulturae"}:
        return "2", "zotero_find_available_pdf; library_link_resolver; interlibrary_loan; author_request"
    return "3", "zotero_find_available_pdf; exact_title_search; institutional_repository; interlibrary_loan; author_request"


def ris_record(row: dict[str, str]) -> str:
    document_type = row.get("document_type", "").casefold()
    kind = "CPAPER" if "conference" in document_type else "CHAP" if "chapter" in document_type else "JOUR"
    lines = [f"TY  - {kind}", f"ID  - {row['canonical_id']}", f"TI  - {row['title']}"]
    for author in (part.strip() for part in row.get("authors", "").split(";") if part.strip()):
        lines.append(f"AU  - {author}")
    if row.get("year"):
        lines.append(f"PY  - {row['year']}")
    if row.get("source_title"):
        lines.append(f"JO  - {row['source_title']}")
    if row.get("doi"):
        lines.append(f"DO  - {row['doi']}")
        lines.append(f"UR  - https://doi.org/{row['doi']}")
    lines.extend([f"N1  - canonical_id: {row['canonical_id']}", "ER  - ", ""])
    return "\n".join(lines)


def run(corpus: Path, missing: Path, output: Path) -> dict[str, object]:
    with corpus.open(encoding="utf-8", newline="") as handle:
        records = {row["canonical_id"]: row for row in csv.DictReader(handle)}
    with missing.open(encoding="utf-8", newline="") as handle:
        missing_rows = list(csv.DictReader(handle))
    if len(missing_rows) != len({row["canonical_id"] for row in missing_rows}):
        raise ValueError("Missing queue contains duplicate canonical_id values")
    output.mkdir(parents=True, exist_ok=False)
    queue = []
    ris = []
    for missing_row in missing_rows:
        source = records[missing_row["canonical_id"]]
        priority, suggested = routes(missing_row["publisher_platform"], source.get("doi", ""))
        merged = {**source, **missing_row}
        queue.append({
            "canonical_id": source["canonical_id"], "doi": source.get("doi", ""),
            "title": source["title"], "year": source.get("year", ""),
            "authors": source.get("authors", ""), "source_title": source.get("source_title", ""),
            "publisher_platform": missing_row["publisher_platform"], "priority": priority,
            "suggested_routes": suggested,
            "scholar_title_search": f"https://scholar.google.com/scholar?q={quote_plus(chr(34) + source['title'] + chr(34))}",
            "library_request_key": source.get("doi", "") or source["title"],
            "author_request_status": "not_requested",
        })
        ris.append(ris_record(merged))
    queue.sort(key=lambda row: (row["priority"], row["publisher_platform"], row["canonical_id"]))
    queue_path = output / "manual_retrieval_queue.csv"
    with queue_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, FIELDS)
        writer.writeheader()
        writer.writerows(queue)
    ris_path = output / "missing_full_text_zotero.ris"
    ris_path.write_text("\n".join(ris), encoding="utf-8")
    manifest = {
        "run_id": output.name,
        "completed_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "records": len(queue), "corpus_sha256": sha256(corpus), "missing_sha256": sha256(missing),
        "queue_sha256": sha256(queue_path), "ris_sha256": sha256(ris_path),
        "limitations": "Google Scholar, library requests, Zotero PDF lookup, and author contact require human review and authorized interaction.",
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=DEFAULT_CORPUS)
    parser.add_argument("--missing", type=Path, default=DEFAULT_MISSING)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    rooted = lambda path: path if path.is_absolute() else ROOT / path
    print(json.dumps(run(rooted(args.corpus), rooted(args.missing), rooted(args.output_dir)), ensure_ascii=False))


if __name__ == "__main__":
    main()
