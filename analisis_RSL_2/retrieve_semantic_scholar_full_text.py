"""Retrieve legal open-access PDF locations reported by Semantic Scholar."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import requests

from retrieve_openalex_full_text import FIELDS, ROOT, retrieve_one


DEFAULT_LEDGER = ROOT / "full_text/ledger_runs/consolidate_20261001_after_springer_all/full_text_ledger.csv"
DEFAULT_OUTPUT = ROOT / "full_text/retrieval_runs/retrieve_20261001_semantic_scholar_oa"
API = "https://api.semanticscholar.org/graph/v1/paper/batch"
USER_AGENT = "EDA-RSL/1.0 (systematic-review legal open-access retrieval)"
USABLE = {"verified", "probable_pending_human_review"}
BLOCKED_HOST_PARTS = ("sci-hub", "libgen")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def legal_oa_url(paper: dict[str, object] | None) -> str:
    if not paper or not paper.get("isOpenAccess"):
        return ""
    location = paper.get("openAccessPdf") or {}
    url = str(location.get("url") or "").strip() if isinstance(location, dict) else ""
    host = urlparse(url).netloc.casefold()
    if urlparse(url).scheme != "https" or any(part in host for part in BLOCKED_HOST_PARTS):
        return ""
    return url


def run(ledger: Path, output: Path, workers: int = 2, timeout: float = 25) -> dict[str, object]:
    with ledger.open(encoding="utf-8", newline="") as handle:
        rows = [
            row for row in csv.DictReader(handle)
            if row["retrieval_state"] not in USABLE and row.get("doi", "")
        ]
    if len(rows) > 500:
        raise ValueError("Semantic Scholar batch requests support at most 500 IDs")
    try:
        response = requests.post(
            API, params={"fields": "title,externalIds,isOpenAccess,openAccessPdf"},
            json={"ids": [f"DOI:{row['doi']}" for row in rows]},
            headers={"User-Agent": USER_AGENT}, timeout=(10, 90),
        )
        api_status = str(response.status_code)
        papers = response.json() if response.status_code == 200 else [None] * len(rows)
    except (requests.RequestException, ValueError):
        api_status = "network_error"
        papers = [None] * len(rows)
    if api_status == "200" and len(papers) != len(rows):
        raise ValueError("Semantic Scholar response does not align with the DOI request")
    output.mkdir(parents=True, exist_ok=False)
    (output / "pdfs").mkdir()
    candidates = []
    results = []
    for row, paper in zip(rows, papers, strict=True):
        if paper is None:
            failure_status = (
                "not_found" if api_status == "200"
                else "http_" + api_status if api_status.isdigit()
                else api_status
            )
            record = {field: "" for field in FIELDS}
            record.update(
                canonical_id=row["canonical_id"], doi=row["doi"], title=row["title"],
                source="semantic_scholar_open_access_pdf",
                status=f"semantic_scholar_{failure_status}",
                attempted_at_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                notes="Semantic Scholar lookup did not return metadata; no download was attempted.",
            )
            results.append(record)
            continue
        url = legal_oa_url(paper)
        if url:
            candidates.append({
                **row, "candidate_url": url,
                "candidate_url_source": "semantic_scholar_open_access_pdf",
                "candidate_license": "", "candidate_version": "unknown",
            })
            continue
        record = {field: "" for field in FIELDS}
        record.update(
            canonical_id=row["canonical_id"], doi=row["doi"], title=row["title"],
            source="semantic_scholar_open_access_pdf", status="no_legal_oa_pdf_link",
            attempted_at_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            notes="Semantic Scholar did not report a legal open-access PDF URL.",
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
        "api_status": api_status,
        "legal_oa_candidates": len(candidates), "status_counts": dict(sorted(counts.items())),
        "log_sha256": sha256(log),
        "method": "Semantic Scholar batch DOI lookup; downloads limited to HTTPS URLs explicitly marked open access",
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
    print(json.dumps(run(args.ledger, args.output_dir, args.workers, args.timeout), ensure_ascii=False))


if __name__ == "__main__":
    main()
