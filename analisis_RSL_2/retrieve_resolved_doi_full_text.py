"""Retrieve explicit official PDF resources found while resolving missing DOIs."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urlparse, urlunparse

import requests

from retrieve_openalex_full_text import FIELDS, ROOT, retrieve_one


DEFAULT_AUDIT = ROOT / "full_text/identifier_runs/resolve_20261001_crossref_no_doi/doi_resolution_audit.csv"
DEFAULT_OUTPUT = ROOT / "full_text/retrieval_runs/retrieve_20261002_resolved_no_doi_resources_v2"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def https_url(value: str) -> str:
    parsed = urlparse(value.strip())
    return urlunparse(parsed._replace(scheme="https")) if parsed.scheme == "http" else value.strip()


def resolve_embedded_pdf(url: str, timeout: float) -> str:
    if "/article/view/" not in urlparse(url).path:
        return url
    try:
        response = requests.get(url, timeout=(8, timeout))
        response.raise_for_status()
    except requests.RequestException:
        return url
    match = re.search(r"[?&]file=([^&\"']+)", response.text)
    if not match:
        return url
    candidate = unquote(match.group(1))
    if (urlparse(candidate).scheme == "https"
            and urlparse(candidate).netloc == urlparse(url).netloc):
        return candidate
    return url


def run(audit: Path, output: Path, workers: int, timeout: float) -> dict[str, object]:
    with audit.open(encoding="utf-8", newline="") as handle:
        rows = []
        for row in csv.DictReader(handle):
            urls = [resolve_embedded_pdf(https_url(url), timeout)
                    for url in row["resource_urls"].split(" | ") if url.strip()]
            if row["match_status"] != "strong_candidate" or not urls:
                continue
            rows.append({
                **row, "doi": row["candidate_doi"], "candidate_url": urls[0],
                "candidate_url_source": "crossref_title_resolution_publisher_link",
                "candidate_license": "", "candidate_version": "publishedVersion",
            })
    if not rows:
        raise ValueError("No strong DOI matches expose official resource URLs")
    output.mkdir(parents=True, exist_ok=False)
    (output / "pdfs").mkdir()
    results = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        jobs = {pool.submit(retrieve_one, row, output, timeout): row for row in rows}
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
        "audit_sha256": sha256(audit), "candidates": len(rows),
        "status_counts": dict(sorted(Counter(row["status"] for row in results).items())),
        "log_sha256": sha256(log),
        "method": "HTTPS retrieval of explicit official resource URLs for strong Crossref title matches",
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path, default=DEFAULT_AUDIT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--timeout", type=float, default=30)
    args = parser.parse_args()
    if not 1 <= args.workers <= 4 or args.timeout <= 0:
        parser.error("Use 1-4 workers and a positive timeout")
    print(json.dumps(run(args.audit, args.output_dir, args.workers, args.timeout), ensure_ascii=False))


if __name__ == "__main__":
    main()
