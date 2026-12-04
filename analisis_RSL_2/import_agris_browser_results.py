"""Import an auditable log from a completed supervised AGRIS browser search."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from retrieve_core_full_text import sha256
from retrieve_openalex_full_text import FIELDS, ROOT


DEFAULT_MISSING = (
    ROOT / "full_text" / "missing_reports"
    / "missing_20261006_after_open_repository_alternatives"
    / "missing_references_by_database.csv"
)
DEFAULT_OUTPUT = ROOT / "full_text" / "retrieval_runs" / "retrieve_20261006_agris_supervised"


def parse_exact(value: str) -> tuple[str, str]:
    canonical_id, separator, url = value.partition("=")
    if not separator or not canonical_id.startswith("ref_") or not url.startswith("https://agris.fao.org/"):
        raise argparse.ArgumentTypeError("exact matches must use canonical_id=https://agris.fao.org/...")
    return canonical_id, url


def run(missing: Path, output: Path, exact_matches: dict[str, str]) -> dict[str, object]:
    with missing.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    identifiers = {row["canonical_id"] for row in rows}
    unknown = sorted(set(exact_matches) - identifiers)
    if unknown:
        raise ValueError(f"Exact AGRIS matches not present in queue: {', '.join(unknown)}")
    output.mkdir(parents=True, exist_ok=False)
    (output / "pdfs").mkdir()
    attempted_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    results = []
    for row in rows:
        result = {field: "" for field in FIELDS}
        result.update(
            canonical_id=row["canonical_id"], doi=row["doi"], title=row["title"],
            source="agris_supervised_browser", attempted_at_utc=attempted_at,
        )
        url = exact_matches.get(row["canonical_id"], "")
        if url:
            result.update(
                candidate_url=url, final_url=url, http_status="200",
                content_type="text/html", status="exact_agris_record_no_pdf",
                notes="Exact AGRIS record exposed only the previously audited DOI route and no PDF link.",
            )
        else:
            result.update(
                status="no_exact_agris_record",
                notes="Supervised AGRIS DOI/title search returned no exact record.",
            )
        results.append(result)
    results.sort(key=lambda row: row["canonical_id"])
    log = output / "pdf_retrieval_log.csv"
    with log.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, FIELDS)
        writer.writeheader()
        writer.writerows(results)
    counts = Counter(row["status"] for row in results)
    manifest = {
        "run_id": output.name,
        "completed_at_utc": attempted_at,
        "missing_sha256": sha256(missing),
        "queries": len(results),
        "status_counts": dict(sorted(counts.items())),
        "log_sha256": sha256(log),
        "method": "Supervised AGRIS browser search by DOI or exact title after manual Cloudflare validation",
        "limitation": "AGRIS results were reviewed in one browser session; no CAPTCHA or rate limit was automated or bypassed.",
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--missing", type=Path, default=DEFAULT_MISSING)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--exact", action="append", type=parse_exact, default=[])
    args = parser.parse_args()
    rooted = lambda path: path if path.is_absolute() else ROOT / path
    exact_matches = dict(args.exact)
    if len(exact_matches) != len(args.exact):
        parser.error("each canonical_id may be supplied only once")
    print(json.dumps(
        run(rooted(args.missing), rooted(args.output_dir), exact_matches),
        ensure_ascii=False,
    ))


if __name__ == "__main__":
    main()
