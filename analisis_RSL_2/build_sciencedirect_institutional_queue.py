"""Resolve missing Elsevier DOIs to official ScienceDirect PII records."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import requests

from retrieve_openalex_full_text import ROOT
from retrieve_institutional_sciencedirect_full_text import sciencedirect_pii


DEFAULT_CORPUS = ROOT / "enrichment_runs/enrich_20260916_v22_candidate_sjr2025/enriched_records.csv"
DEFAULT_LEDGER = ROOT / "full_text/ledger_runs/consolidate_20261001_after_institutional_recheck_clean/full_text_ledger.csv"
DEFAULT_OUTPUT = ROOT / "full_text/queue_runs/sciencedirect_20261001_all_missing"
USER_AGENT = "EDA-RSL/1.0 (systematic-review institutional full-text audit)"
PII_PATTERN = re.compile(r"/pii/([A-Z0-9]+)", re.I)
USABLE = {"verified", "probable_pending_human_review"}
LOG_FIELDS = ("canonical_id", "doi", "title", "pii", "status", "resolved_url", "notes")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve(row: dict[str, str], timeout: float) -> tuple[dict[str, str], dict[str, str]]:
    pii = sciencedirect_pii(row)
    final_url = ""
    status = "pii_from_corpus" if pii else ""
    notes = ""
    if not pii:
        try:
            response = requests.head(
                f"https://doi.org/{row['doi']}", allow_redirects=True,
                headers={"User-Agent": USER_AGENT}, timeout=(8, timeout),
            )
            final_url = response.url
            match = PII_PATTERN.search(final_url)
            if match:
                pii = match.group(1)
                status = "pii_resolved_from_doi"
            else:
                status = f"doi_http_{response.status_code}_without_pii"
        except requests.RequestException as error:
            status = "doi_resolution_error"
            notes = type(error).__name__
    candidate = dict(row)
    candidate["sciencedirect_pii"] = pii
    log = {
        "canonical_id": row["canonical_id"], "doi": row["doi"], "title": row["title"],
        "pii": pii, "status": status, "resolved_url": final_url, "notes": notes,
    }
    return candidate, log


def run(corpus: Path, ledger: Path, output: Path, workers: int = 2,
        timeout: float = 20) -> dict[str, object]:
    with ledger.open(encoding="utf-8", newline="") as handle:
        missing = {
            row["canonical_id"] for row in csv.DictReader(handle)
            if row["retrieval_state"] not in USABLE
        }
    with corpus.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        fieldnames = list(reader.fieldnames or [])
        rows = [
            row for row in reader
            if row["canonical_id"] in missing and row.get("doi", "").casefold().startswith("10.1016/")
        ]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        resolved = list(pool.map(lambda row: resolve(row, timeout), rows))
    candidates = [row for row, log in resolved if log["pii"]]
    logs = [log for _, log in resolved]
    output.mkdir(parents=True, exist_ok=False)
    queue = output / "sciencedirect_candidates.csv"
    with queue.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames)
        writer.writeheader()
        writer.writerows(candidates)
    resolution_log = output / "pii_resolution_log.csv"
    with resolution_log.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, LOG_FIELDS)
        writer.writeheader()
        writer.writerows(logs)
    counts = Counter(log["status"] for log in logs)
    manifest = {
        "run_id": output.name, "completed_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "corpus_sha256": sha256(corpus), "ledger_sha256": sha256(ledger),
        "missing_elsevier_dois": len(rows), "resolved_pii": len(candidates),
        "status_counts": dict(sorted(counts.items())),
        "queue_sha256": sha256(queue), "resolution_log_sha256": sha256(resolution_log),
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=DEFAULT_CORPUS)
    parser.add_argument("--ledger", type=Path, default=DEFAULT_LEDGER)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--timeout", type=float, default=20)
    args = parser.parse_args()
    if not 1 <= args.workers <= 4 or args.timeout <= 0:
        parser.error("Use 1-4 workers and a positive timeout")
    print(json.dumps(run(args.corpus, args.ledger, args.output_dir,
                         args.workers, args.timeout), ensure_ascii=False))


if __name__ == "__main__":
    main()
