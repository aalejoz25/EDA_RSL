"""Retrieve legal PDFs from DOAJ, Zenodo, and HAL for missing records."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

import requests

from retrieve_lareferencia_full_text import legal_https, normalized_title, repository_pdf_urls
from retrieve_openalex_full_text import FIELDS, ROOT, valid_pdf


DEFAULT_LEDGER = (
    ROOT / "full_text" / "ledger_runs" / "consolidate_20261005_after_unpaywall"
    / "full_text_ledger.csv"
)
DEFAULT_OUTPUT = ROOT / "full_text" / "retrieval_runs" / "retrieve_20261005_open_databases"
USER_AGENT = "EDA-RSL/1.0 (systematic-review legal repository retrieval)"
USABLE = {"verified", "probable_pending_human_review"}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def exact_title(expected: str, actual: str) -> bool:
    return normalized_title(expected) == normalized_title(actual)


def query_doaj(session: requests.Session, row: dict[str, str], timeout: float) -> list[str]:
    query = f'doi.exact:"{row["doi"]}"' if row["doi"] else f'title.exact:"{row["title"]}"'
    response = session.get(
        "https://doaj.org/api/search/articles/" + quote(query, safe=""), timeout=(8, timeout)
    )
    response.raise_for_status()
    urls = []
    for wrapper in response.json().get("results") or []:
        record = wrapper.get("bibjson") or {}
        if not exact_title(row["title"], str(record.get("title") or "")):
            continue
        for link in record.get("link") or []:
            url = str(link.get("url") or "") if isinstance(link, dict) else ""
            if legal_https(url) and url not in urls:
                urls.append(url)
    return urls


def query_zenodo(session: requests.Session, row: dict[str, str], timeout: float) -> list[str]:
    query = f'doi:"{row["doi"]}"' if row["doi"] else f'metadata.title:"{row["title"]}"'
    response = session.get(
        "https://zenodo.org/api/records", params={"q": query, "size": 10}, timeout=(8, timeout)
    )
    response.raise_for_status()
    urls = []
    for record in (response.json().get("hits") or {}).get("hits") or []:
        metadata = record.get("metadata") or {}
        if not exact_title(row["title"], str(metadata.get("title") or "")):
            continue
        for file_record in record.get("files") or []:
            links = file_record.get("links") or {} if isinstance(file_record, dict) else {}
            url = str(links.get("content") or links.get("self") or "")
            if legal_https(url) and url not in urls:
                urls.append(url)
    return urls


def query_hal(session: requests.Session, row: dict[str, str], timeout: float) -> list[str]:
    escaped = (row["doi"] or row["title"]).replace('"', '\\"')
    query = f'doiId_s:"{escaped}"' if row["doi"] else f'title_t:"{escaped}"'
    response = session.get(
        "https://api.archives-ouvertes.fr/search/",
        params={"q": query, "fl": "title_s,fileMain_s,uri_s,doiId_s", "rows": 10, "wt": "json"},
        timeout=(8, timeout),
    )
    response.raise_for_status()
    urls = []
    for record in (response.json().get("response") or {}).get("docs") or []:
        title = record.get("title_s") or ""
        title = title[0] if isinstance(title, list) and title else title
        if not exact_title(row["title"], str(title)):
            continue
        for url in record.get("fileMain_s") or []:
            if legal_https(str(url)) and str(url) not in urls:
                urls.append(str(url))
    return urls


def download_candidate(session: requests.Session, url: str,
                       timeout: float) -> tuple[bytes, str, str] | None:
    try:
        response = session.get(url, timeout=(8, timeout), allow_redirects=True)
        if response.status_code == 200 and legal_https(response.url) and valid_pdf(response.content):
            return response.content, response.url, response.headers.get("content-type", "")
        pdf_urls = repository_pdf_urls(session, url, timeout)
    except requests.RequestException:
        return None
    for pdf_url in pdf_urls:
        try:
            response = session.get(pdf_url, timeout=(8, timeout), allow_redirects=True)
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
        attempted_at_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
    )
    errors = []
    for source, query in (
        ("doaj", query_doaj), ("zenodo", query_zenodo), ("hal", query_hal),
    ):
        try:
            urls = query(session, row, timeout)
        except (requests.RequestException, ValueError, TypeError):
            errors.append(source)
            continue
        for url in urls:
            downloaded = download_candidate(session, url, timeout)
            if not downloaded:
                continue
            data, final_url, content_type = downloaded
            target = output / "pdfs" / f"{row['canonical_id']}.pdf"
            target.write_bytes(data)
            result.update(
                source=f"{source}_open_database", candidate_url=url, final_url=final_url,
                http_status="200", content_type=content_type,
                file_path=str(target.relative_to(ROOT)), size_bytes=str(len(data)),
                sha256=hashlib.sha256(data).hexdigest(),
                status="retrieved_pending_bibliographic_validation",
                notes=f"Retrieved from {source.upper()} after an exact-title match; bibliographic validation remains pending.",
            )
            return result
    if len(errors) == 3:
        result.update(
            source="open_database_lookup", status="open_database_lookup_error",
            notes="DOAJ, Zenodo, and HAL lookups failed.",
        )
    else:
        result.update(
            source="open_database_lookup", status="no_exact_open_database_pdf",
            notes="DOAJ, Zenodo, and HAL exposed no retrievable PDF with an exact-title match."
            + (f" Lookup errors: {', '.join(errors)}." if errors else ""),
        )
    return result


def run(ledger: Path, output: Path, timeout: float = 30,
        delay: float = 0.2) -> dict[str, object]:
    with ledger.open(encoding="utf-8", newline="") as handle:
        rows = [row for row in csv.DictReader(handle) if row["retrieval_state"] not in USABLE]
    output.mkdir(parents=True, exist_ok=False)
    (output / "pdfs").mkdir()
    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT
    results = []
    for row in rows:
        results.append(retrieve_one(session, row, output, timeout))
        time.sleep(delay)
    log = output / "pdf_retrieval_log.csv"
    with log.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, FIELDS)
        writer.writeheader()
        writer.writerows(results)
    counts = Counter(row["status"] for row in results)
    source_counts = Counter(row["source"] for row in results if row["status"] == "retrieved_pending_bibliographic_validation")
    manifest = {
        "run_id": output.name,
        "completed_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "ledger_sha256": sha256(ledger), "queries": len(rows),
        "status_counts": dict(sorted(counts.items())),
        "retrieved_by_source": dict(sorted(source_counts.items())), "log_sha256": sha256(log),
        "method": "DOAJ, Zenodo, and HAL DOI/title lookup with exact-title matching and HTTPS PDF validation",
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
    parser.add_argument("--delay", type=float, default=0.2)
    args = parser.parse_args()
    if args.timeout <= 0 or args.delay < 0:
        parser.error("timeout must be positive and delay cannot be negative")
    rooted = lambda path: path if path.is_absolute() else ROOT / path
    print(json.dumps(run(rooted(args.ledger), rooted(args.output_dir), args.timeout, args.delay), ensure_ascii=False))


if __name__ == "__main__":
    main()
