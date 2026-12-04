"""Retrieve a reviewed queue of explicit official or repository PDF URLs."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

from retrieve_openalex_full_text import FIELDS, ROOT, retrieve_one


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(queue: Path, output: Path, workers: int, timeout: float,
        ignore_existing: bool = False) -> dict[str, object]:
    with queue.open(encoding="utf-8", newline="") as handle:
        rows = [
            {
                **row, "candidate_url_source": row.get("candidate_url_source") or "curated_official_pdf",
                "candidate_license": row.get("candidate_license", ""),
                "candidate_version": row.get("candidate_version") or "publishedVersion",
            }
            for row in csv.DictReader(handle)
        ]
    if not rows or len(rows) != len({row["canonical_id"] for row in rows}):
        raise ValueError("The curated queue must contain unique canonical IDs")
    output.mkdir(parents=True, exist_ok=False)
    (output / "pdfs").mkdir()
    results = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        jobs = {
            pool.submit(retrieve_one, row, output, timeout, ignore_existing): row
            for row in rows
        }
        for future in as_completed(jobs):
            results.append(future.result())
    results.sort(key=lambda row: row["canonical_id"])
    log = output / "pdf_retrieval_log.csv"
    with log.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, FIELDS)
        writer.writeheader()
        writer.writerows(results)
    manifest = {
        "run_id": output.name, "completed_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "queue_sha256": sha256(queue), "candidates": len(rows),
        "status_counts": dict(sorted(Counter(row["status"] for row in results).items())),
        "log_sha256": sha256(log),
        "method": "HTTPS retrieval from manually reviewed official publisher or repository PDF URLs",
        "ignored_preexisting_candidates": ignore_existing,
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--queue", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--timeout", type=float, default=30)
    parser.add_argument("--ignore-existing", action="store_true",
                        help="Download reviewed replacements even when an older candidate exists")
    args = parser.parse_args()
    if not 1 <= args.workers <= 4 or args.timeout <= 0:
        parser.error("Use 1-4 workers and a positive timeout")
    rooted = lambda path: path if path.is_absolute() else ROOT / path
    print(json.dumps(run(rooted(args.queue), rooted(args.output_dir),
                         args.workers, args.timeout, args.ignore_existing), ensure_ascii=False))


if __name__ == "__main__":
    main()
