"""Retrieve open-access PDFs indexed by Europe PMC for missing DOI records."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

import requests

from retrieve_openalex_full_text import FIELDS, ROOT, retrieve_one


DEFAULT_LEDGER = ROOT / "full_text/ledger_runs/consolidate_20261001_after_oa_retry/full_text_ledger.csv"
DEFAULT_OUTPUT = ROOT / "full_text/retrieval_runs/retrieve_20261001_europe_pmc_oa"
API = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
USER_AGENT = "EDA-RSL/1.0 (systematic-review legal open-access retrieval)"
USABLE = {"verified", "probable_pending_human_review"}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pdf_url(result: dict[str, object]) -> str:
    if result.get("isOpenAccess") != "Y":
        return ""
    urls = (result.get("fullTextUrlList") or {}).get("fullTextUrl", [])
    for item in urls:
        if item.get("documentStyle") == "pdf" and str(item.get("url") or "").startswith("https://"):
            return str(item["url"])
    pmcid = str(result.get("pmcid") or "").strip()
    return f"https://europepmc.org/articles/{pmcid}?pdf=render" if pmcid else ""


def batches(items: list[dict[str, str]], size: int = 20):
    for start in range(0, len(items), size):
        yield items[start:start + size]


def run(ledger: Path, output: Path, workers: int = 2, timeout: float = 25) -> dict[str, object]:
    with ledger.open(encoding="utf-8", newline="") as handle:
        rows = [
            row for row in csv.DictReader(handle)
            if row["retrieval_state"] not in USABLE and row.get("doi", "")
        ]
    indexed: dict[str, dict[str, object]] = {}
    api_statuses = Counter()
    for batch in batches(rows):
        query = "OPEN_ACCESS:Y AND (" + " OR ".join(f'DOI:"{row["doi"]}"' for row in batch) + ")"
        response = requests.get(
            API, params={"query": query, "format": "json", "resultType": "core", "pageSize": 100},
            headers={"User-Agent": USER_AGENT}, timeout=(10, 60),
        )
        api_statuses[str(response.status_code)] += 1
        if response.status_code == 200:
            for result in response.json().get("resultList", {}).get("result", []):
                doi = str(result.get("doi") or "").casefold()
                if doi:
                    indexed[doi] = result
        time.sleep(0.2)
    output.mkdir(parents=True, exist_ok=False)
    (output / "pdfs").mkdir()
    candidates = []
    results = []
    for row in rows:
        result = indexed.get(row["doi"].casefold(), {})
        url = pdf_url(result)
        if url:
            candidates.append({
                **row, "candidate_url": url, "candidate_url_source": "europe_pmc_open_access",
                "candidate_license": "", "candidate_version": "publishedVersion",
            })
            continue
        record = {field: "" for field in FIELDS}
        record.update(
            canonical_id=row["canonical_id"], doi=row["doi"], title=row["title"],
            source="europe_pmc_open_access", status="no_legal_oa_pdf_link",
            attempted_at_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            notes="Europe PMC did not report an open-access PDF for this DOI.",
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
        "run_id": output.name, "completed_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "ledger_sha256": sha256(ledger), "doi_queries": len(rows), "indexed_oa_records": len(indexed),
        "legal_oa_candidates": len(candidates), "api_status_counts": dict(sorted(api_statuses.items())),
        "status_counts": dict(sorted(counts.items())), "log_sha256": sha256(log),
        "method": "Europe PMC batched DOI search restricted to OPEN_ACCESS:Y",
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
    print(json.dumps(run(args.ledger, args.output_dir, args.workers, args.timeout), ensure_ascii=False))


if __name__ == "__main__":
    main()
