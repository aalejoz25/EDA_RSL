"""Refresh legal OpenAlex OA PDF locations for every missing record with a DOI."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

import requests

from retrieve_openalex_full_text import FIELDS, ROOT, retrieve_one


DEFAULT_LEDGER = ROOT / "full_text/ledger_runs/consolidate_20261001_after_springer_all/full_text_ledger.csv"
DEFAULT_OUTPUT = ROOT / "full_text/retrieval_runs/retrieve_20261001_openalex_missing_by_doi"
API = "https://api.openalex.org/works"
USER_AGENT = "EDA-RSL/1.0 (systematic-review legal open-access retrieval)"
USABLE = {"verified", "probable_pending_human_review"}
BLOCKED_HOST_PARTS = ("sci-hub", "libgen")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalize_doi(value: str) -> str:
    return value.casefold().removeprefix("https://doi.org/").strip()


def legal_oa_location(work: dict[str, object]) -> dict[str, object]:
    locations = [work.get("best_oa_location") or {}, *(work.get("locations") or [])]
    for location in locations:
        if not isinstance(location, dict) or not location.get("is_oa"):
            continue
        url = str(location.get("pdf_url") or "").strip()
        host = requests.utils.urlparse(url).netloc.casefold()
        if url.startswith("https://") and not any(part in host for part in BLOCKED_HOST_PARTS):
            return location
    return {}


def chunks(items: list[dict[str, str]], size: int = 100):
    for start in range(0, len(items), size):
        yield items[start:start + size]


def run(ledger: Path, output: Path, workers: int = 2, timeout: float = 25) -> dict[str, object]:
    with ledger.open(encoding="utf-8", newline="") as handle:
        rows = [
            row for row in csv.DictReader(handle)
            if row["retrieval_state"] not in USABLE and row.get("doi", "")
        ]
    works: dict[str, dict[str, object]] = {}
    api_statuses = Counter()
    for batch in chunks(rows):
        try:
            response = requests.get(
                API,
                params={
                    "filter": "doi:" + "|".join(f"https://doi.org/{row['doi']}" for row in batch),
                    "per-page": "100",
                    "select": "doi,display_name,best_oa_location,locations",
                },
                headers={"User-Agent": USER_AGENT}, timeout=(timeout, max(60, timeout)),
            )
        except requests.RequestException:
            api_statuses["network_error"] += 1
            continue
        api_statuses[str(response.status_code)] += 1
        if response.status_code != 200:
            continue
        for work in response.json().get("results", []):
            doi = normalize_doi(str(work.get("doi") or ""))
            if doi:
                works[doi] = work
    output.mkdir(parents=True, exist_ok=False)
    (output / "pdfs").mkdir()
    candidates = []
    results = []
    for row in rows:
        work = works.get(normalize_doi(row["doi"]), {})
        location = legal_oa_location(work)
        if location:
            candidates.append({
                **row, "candidate_url": str(location["pdf_url"]),
                "candidate_url_source": "openalex_live_doi_oa_location",
                "candidate_license": str(location.get("license") or ""),
                "candidate_version": str(location.get("version") or ""),
            })
            continue
        record = {field: "" for field in FIELDS}
        record.update(
            canonical_id=row["canonical_id"], doi=row["doi"], title=row["title"],
            source="openalex_live_doi_oa_location", status="no_legal_oa_pdf_link",
            attempted_at_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            notes="The live OpenAlex DOI record did not expose a legal OA PDF URL.",
        )
        results.append(record)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        jobs = {pool.submit(retrieve_one, row, output, timeout): row for row in candidates}
        for future in as_completed(jobs):
            results.append(future.result())
    results.sort(key=lambda row: row["canonical_id"])
    log = output / "pdf_retrieval_log.csv"
    with log.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, FIELDS)
        writer.writeheader()
        writer.writerows(results)
    counts = Counter(row["status"] for row in results)
    manifest = {
        "run_id": output.name,
        "completed_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "ledger_sha256": sha256(ledger), "doi_queries": len(rows),
        "openalex_records": len(works), "legal_oa_candidates": len(candidates),
        "api_status_counts": dict(sorted(api_statuses.items())),
        "status_counts": dict(sorted(counts.items())), "log_sha256": sha256(log),
        "method": "Live OpenAlex DOI batch lookup; HTTPS downloads limited to locations explicitly marked open access",
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", type=Path, default=DEFAULT_LEDGER)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--timeout", type=float, default=25)
    args = parser.parse_args()
    if not 1 <= args.workers <= 4 or args.timeout <= 0:
        parser.error("Use 1-4 workers and a positive timeout")
    rooted = lambda path: path if path.is_absolute() else ROOT / path
    print(json.dumps(run(rooted(args.ledger), rooted(args.output_dir),
                         args.workers, args.timeout), ensure_ascii=False))


if __name__ == "__main__":
    main()
