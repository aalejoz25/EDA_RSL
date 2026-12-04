"""Retrieve publisher PDF links exposed by Crossref for missing corpus records."""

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
from urllib.parse import quote, urlparse

import requests

from retrieve_openalex_full_text import FIELDS, ROOT, retrieve_one


DEFAULT_CORPUS = ROOT / "enrichment_runs/enrich_20260916_v22_candidate_sjr2025/enriched_records.csv"
DEFAULT_LEDGER = ROOT / "full_text/ledger_runs/consolidate_20260930_after_ieee/full_text_ledger.csv"
USER_AGENT = "EDA-RSL/1.0 (systematic-review full-text audit)"
USABLE_STATES = {"verified", "probable_pending_human_review"}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def crossref_pdf_url(message: dict[str, object]) -> str:
    links = message.get("link") or []
    candidates = [
        str(link.get("URL") or "").strip() for link in links
        if isinstance(link, dict)
        and (
            "pdf" in str(link.get("content-type") or "").casefold()
            or urlparse(str(link.get("URL") or "")).path.casefold().endswith("/pdf")
            or urlparse(str(link.get("URL") or "")).path.casefold().endswith(".pdf")
        )
    ]
    return next((url for url in candidates if urlparse(url).scheme == "https"), "")


def publisher_pdf_fallback(doi: str) -> str:
    if doi.casefold().startswith("10.1007/"):
        return f"https://link.springer.com/content/pdf/{doi}.pdf"
    return ""


def lookup(row: dict[str, str], timeout: float) -> dict[str, str]:
    result = dict(row)
    try:
        response = requests.get(
            f"https://api.crossref.org/works/{quote(row['doi'], safe='')}",
            headers={"User-Agent": USER_AGENT}, timeout=(8, timeout),
        )
        result["lookup_status"] = f"crossref_http_{response.status_code}"
        if response.status_code == 200:
            result["candidate_url"] = (
                crossref_pdf_url(response.json()["message"])
                or publisher_pdf_fallback(row["doi"])
            )
            result["lookup_status"] = "new_pdf_link" if result["candidate_url"] else "crossref_no_pdf_link"
    except (requests.RequestException, ValueError, KeyError, TypeError):
        result["lookup_status"] = "crossref_lookup_error"
    return result


def run(corpus: Path, ledger: Path, output: Path, doi_prefix: str,
        workers: int = 2, timeout: float = 20, delay: float = 0) -> dict[str, object]:
    with ledger.open(encoding="utf-8", newline="") as handle:
        missing = {
            row["canonical_id"] for row in csv.DictReader(handle)
            if row["retrieval_state"] not in USABLE_STATES
        }
    with corpus.open(encoding="utf-8", newline="") as handle:
        rows = [
            {
                **row, "candidate_url": "", "candidate_url_source": "crossref_publisher_link",
                "candidate_license": "", "candidate_version": "publishedVersion",
            }
            for row in csv.DictReader(handle)
            if row["canonical_id"] in missing
            and row.get("doi", "").casefold().startswith(doi_prefix.casefold())
        ]
    if not rows:
        raise ValueError("No missing records match the DOI prefix")
    output.mkdir(parents=True, exist_ok=False)
    (output / "pdfs").mkdir()
    if delay:
        looked_up = []
        for row in rows:
            looked_up.append(lookup(row, timeout))
            time.sleep(delay)
    else:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            looked_up = list(pool.map(lambda row: lookup(row, timeout), rows))
    results: list[dict[str, str]] = []
    downloadable = [row for row in looked_up if row["lookup_status"] == "new_pdf_link"]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        jobs = {pool.submit(retrieve_one, row, output, timeout): row for row in downloadable}
        for future in as_completed(jobs):
            results.append(future.result())
    for row in looked_up:
        if row["lookup_status"] == "new_pdf_link":
            continue
        record = {field: "" for field in FIELDS}
        record.update(
            canonical_id=row["canonical_id"], doi=row["doi"], title=row["title"],
            source="crossref_publisher_link", status=row["lookup_status"],
            attempted_at_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            notes="Crossref did not expose a direct publisher PDF link.",
        )
        results.append(record)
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
        "corpus_sha256": sha256(corpus), "ledger_sha256": sha256(ledger),
        "doi_prefix": doi_prefix, "candidates": len(rows), "lookup_delay_seconds": delay,
        "direct_pdf_links": len(downloadable), "status_counts": dict(sorted(counts.items())),
        "log_sha256": sha256(log),
        "method": "Crossref DOI lookup followed by HTTPS retrieval of explicit publisher PDF links",
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=DEFAULT_CORPUS)
    parser.add_argument("--ledger", type=Path, default=DEFAULT_LEDGER)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--doi-prefix", required=True)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--timeout", type=float, default=20)
    parser.add_argument("--delay", type=float, default=0)
    args = parser.parse_args()
    if not 1 <= args.workers <= 4 or args.timeout <= 0 or args.delay < 0:
        parser.error("Use 1-4 workers, a positive timeout, and a non-negative delay")
    rooted = lambda path: path if path.is_absolute() else ROOT / path
    print(json.dumps(run(rooted(args.corpus), rooted(args.ledger), rooted(args.output_dir),
                         args.doi_prefix, args.workers, args.timeout, args.delay), ensure_ascii=False))


if __name__ == "__main__":
    main()
