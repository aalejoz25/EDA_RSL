"""Retrieve legal open-access PDF candidates indexed by the CORE API."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import requests

from retrieve_lareferencia_full_text import legal_https, normalized_title, repository_pdf_urls
from retrieve_openalex_full_text import FIELDS, ROOT, valid_pdf


API = "https://api.core.ac.uk/v3/search/works"
DEFAULT_LEDGER = (
    ROOT / "full_text" / "ledger_runs"
    / "consolidate_20261005_after_scopus_recheck_complete" / "full_text_ledger.csv"
)
DEFAULT_OUTPUT = ROOT / "full_text" / "retrieval_runs" / "retrieve_20261006_core"
USER_AGENT = "EDA-RSL/1.0 (systematic-review legal OA retrieval)"
USABLE = {"verified", "probable_pending_human_review"}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def exact_match(row: dict[str, str], work: dict[str, object]) -> bool:
    expected_doi = row["doi"].strip().casefold()
    actual_doi = str(work.get("doi") or "").strip().casefold()
    if expected_doi and actual_doi == expected_doi:
        return True
    actual_title = normalized_title(str(work.get("title") or ""))
    return any(normalized_title(title) == actual_title for title in title_variants(row["title"]))


def title_variants(title: str) -> list[str]:
    variants = [title]
    if "; [" in title:
        variants.append(title.split("; [", 1)[0])
    return variants


def core_title_query(title: str) -> str:
    primary = title_variants(title)[-1]
    escaped = re.sub(r'([+\-!(){}\[\]^"~*?:\\/])', r'\\\1', primary)
    return f'title:"{escaped}"'


def candidate_urls(work: dict[str, object]) -> list[str]:
    raw = [work.get("downloadUrl"), *(work.get("sourceFulltextUrls") or [])]
    urls = []
    for value in raw:
        url = str(value or "").strip()
        if legal_https(url) and url not in urls:
            urls.append(url)
    return urls


def query_core(session: requests.Session, title: str, doi: str,
               timeout: float) -> tuple[list[dict[str, object]], str]:
    queries = [core_title_query(title)]
    if doi:
        queries.append(f'doi:"{doi}"')
    last_status = "http_500"
    for query in queries:
        for attempt in range(2):
            try:
                response = session.get(
                    API, params={"q": query, "limit": 10}, timeout=(8, timeout),
                )
            except requests.RequestException:
                return [], "network_error"
            retry_after = response.headers.get("Retry-After")
            if response.status_code == 429 and attempt == 0 and retry_after:
                try:
                    wait = max(float(retry_after), 10.0)
                except ValueError:
                    wait = 10.0
                time.sleep(wait)
                continue
            last_status = f"http_{response.status_code}"
            break
        if response.status_code == 500 and query != queries[-1]:
            continue
        if response.status_code != 200:
            return [], last_status
        try:
            results = response.json().get("results") or []
        except (ValueError, TypeError):
            return [], "invalid_response"
        return [item for item in results if isinstance(item, dict)], "ok"
    return [], last_status


def download_candidate(session: requests.Session, url: str,
                       timeout: float) -> tuple[bytes, str, str] | None:
    try:
        response = session.get(url, timeout=(8, timeout), allow_redirects=True)
        if response.status_code == 200 and legal_https(response.url) and valid_pdf(response.content):
            return response.content, response.url, response.headers.get("content-type", "")
        alternatives = repository_pdf_urls(session, url, timeout)
    except requests.RequestException:
        return None
    for candidate in alternatives:
        try:
            response = session.get(candidate, timeout=(8, timeout), allow_redirects=True)
        except requests.RequestException:
            continue
        if response.status_code == 200 and legal_https(response.url) and valid_pdf(response.content):
            return response.content, response.url, response.headers.get("content-type", "")
    return None


def retrieve_one(session: requests.Session, row: dict[str, str], output: Path,
                 timeout: float) -> dict[str, str]:
    result = {field: "" for field in FIELDS}
    result.update(
        canonical_id=row["canonical_id"], doi=row["doi"], title=row["title"],
        source="core_api", attempted_at_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
    )
    works, lookup_status = query_core(session, row["title"], row["doi"], timeout)
    if lookup_status != "ok":
        result.update(
            status=f"core_{lookup_status}",
            notes="CORE lookup failed; no download was attempted.",
        )
        return result
    matches = [work for work in works if exact_match(row, work)]
    if not matches:
        result.update(
            status="no_exact_core_record",
            notes="CORE returned no record with an exact DOI or normalized-title match.",
        )
        return result
    urls = []
    for work in matches:
        for url in candidate_urls(work):
            if url not in urls:
                urls.append(url)
    if not urls:
        result.update(
            status="exact_core_record_no_pdf",
            notes="CORE indexed an exact record but exposed no legal HTTPS full-text URL.",
        )
        return result
    for url in urls:
        downloaded = download_candidate(session, url, timeout)
        if not downloaded:
            continue
        data, final_url, content_type = downloaded
        target = output / "pdfs" / f"{row['canonical_id']}.pdf"
        target.write_bytes(data)
        result.update(
            candidate_url=url, final_url=final_url, http_status="200",
            content_type=content_type, file_path=str(target.relative_to(ROOT)),
            size_bytes=str(len(data)), sha256=hashlib.sha256(data).hexdigest(),
            status="retrieved_pending_bibliographic_validation",
            notes="Retrieved from an exact CORE record; bibliographic validation remains pending.",
        )
        return result
    result.update(
        candidate_url=urls[0], status="core_pdf_not_retrieved",
        notes="CORE exposed full-text URLs, but none served a structurally valid PDF.",
    )
    return result


def write_log(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def run(ledger: Path, output: Path, timeout: float = 30,
        delay: float = 2.1, resume_partial: bool = False,
        retry_log: Path | None = None) -> dict[str, object]:
    with ledger.open(encoding="utf-8", newline="") as handle:
        rows = [row for row in csv.DictReader(handle) if row["retrieval_state"] not in USABLE]
    if retry_log:
        with retry_log.open(encoding="utf-8", newline="") as handle:
            retry_ids = {
                row["canonical_id"] for row in csv.DictReader(handle)
                if row["status"].startswith("core_http_")
                or row["status"] in {"core_network_error", "core_invalid_response"}
            }
        rows = [row for row in rows if row["canonical_id"] in retry_ids]
    output.mkdir(parents=True, exist_ok=resume_partial)
    (output / "pdfs").mkdir(exist_ok=resume_partial)
    partial_log = output / "partial_pdf_retrieval_log.csv"
    results = []
    if resume_partial and partial_log.exists():
        with partial_log.open(encoding="utf-8", newline="") as handle:
            results = list(csv.DictReader(handle))
    completed = {row["canonical_id"] for row in results}
    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT
    api_key = os.environ.get("CORE_API_KEY", "").strip()
    if api_key:
        session.headers["Authorization"] = f"Bearer {api_key}"
    for row in rows:
        if row["canonical_id"] in completed:
            continue
        results.append(retrieve_one(session, row, output, timeout))
        write_log(partial_log, results)
        time.sleep(delay)
    results.sort(key=lambda row: row["canonical_id"])
    log = output / "pdf_retrieval_log.csv"
    write_log(log, results)
    partial_log.unlink(missing_ok=True)
    counts = Counter(row["status"] for row in results)
    manifest = {
        "run_id": output.name,
        "completed_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "ledger_sha256": sha256(ledger), "queries": len(rows),
        "api_key_configured": bool(api_key), "delay_seconds": delay,
        "retry_log": str(retry_log.relative_to(ROOT)) if retry_log else "",
        "status_counts": dict(sorted(counts.items())), "log_sha256": sha256(log),
        "method": "CORE title search with exact DOI/title matching and legal HTTPS PDF validation",
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", type=Path, default=DEFAULT_LEDGER)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--timeout", type=float, default=30)
    parser.add_argument("--delay", type=float, default=2.1)
    parser.add_argument("--resume-partial", action="store_true")
    parser.add_argument("--retry-log", type=Path)
    args = parser.parse_args()
    if args.timeout <= 0 or args.delay < 2.1:
        parser.error("timeout must be positive and anonymous CORE delay must be at least 2.1 seconds")
    rooted = lambda path: path if path.is_absolute() else ROOT / path
    print(json.dumps(
        run(rooted(args.ledger), rooted(args.output_dir), args.timeout, args.delay,
            args.resume_partial, rooted(args.retry_log) if args.retry_log else None),
        ensure_ascii=False,
    ))


if __name__ == "__main__":
    main()
