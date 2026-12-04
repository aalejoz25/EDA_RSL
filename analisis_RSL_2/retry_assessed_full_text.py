"""Retry reviewed legal URLs from an official-route assessment."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from retrieve_openalex_full_text import FIELDS, ROOT, retrieve_one


DEFAULT_ASSESSMENT = (
    ROOT / "full_text/official_retry_assessments"
    / "assessment_20261009_after_official_plan/official_retry_assessment.csv"
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def candidates(row: dict[str, str]) -> list[dict[str, str]]:
    if row.get("priority") != "1":
        return []
    return [
        {
            **row,
            "candidate_url": url.strip(),
            "candidate_url_source": "official_retry_assessment_priority_1",
            "candidate_license": "",
            "candidate_version": "unknown",
        }
        for url in row.get("candidate_urls", "").split(";")
        if url.strip().startswith("https://")
    ]


def run(assessment: Path, output: Path, timeout: float) -> dict[str, object]:
    with assessment.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    selected = [(row, candidates(row)) for row in rows if row.get("priority") == "1"]
    output.mkdir(parents=True, exist_ok=False)
    (output / "pdfs").mkdir()
    results = []
    for row, urls in selected:
        if not urls:
            result = {field: "" for field in FIELDS}
            result.update(
                canonical_id=row["canonical_id"], doi=row.get("doi", ""),
                title=row["title"], source="official_retry_assessment_priority_1",
                status="no_reviewed_https_candidate",
                attempted_at_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                notes="Priority-1 assessment contains no reviewed HTTPS candidate URL.",
            )
            results.append(result)
            continue
        for candidate in urls:
            result = retrieve_one(candidate, output, timeout, ignore_existing=True)
            results.append(result)
            if result["status"] == "retrieved_pending_bibliographic_validation":
                break
    log = output / "pdf_retrieval_log.csv"
    with log.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, FIELDS)
        writer.writeheader()
        writer.writerows(results)
    counts = Counter(row["status"] for row in results)
    manifest = {
        "run_id": output.name,
        "completed_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "assessment_sha256": sha256(assessment),
        "priority_1_records": len(selected),
        "url_attempts": len(results),
        "status_counts": dict(sorted(counts.items())),
        "log_sha256": sha256(log),
        "method": "One final retry of reviewed HTTPS publisher and repository URLs; no access controls bypassed.",
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assessment", type=Path, default=DEFAULT_ASSESSMENT)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--timeout", type=float, default=45)
    args = parser.parse_args()
    if args.timeout <= 0:
        parser.error("timeout must be positive")
    rooted = lambda path: path if path.is_absolute() else ROOT / path
    print(json.dumps(run(rooted(args.assessment), rooted(args.output_dir), args.timeout),
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
