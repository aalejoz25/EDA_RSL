"""Retrieve legal PDF candidates from public Figshare articles."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import requests

from retrieve_core_full_text import exact_match, sha256
from retrieve_lareferencia_full_text import legal_https
from retrieve_openalex_full_text import FIELDS, ROOT, valid_pdf


API = "https://api.figshare.com/v2"
DEFAULT_LEDGER = (
    ROOT / "full_text" / "ledger_runs" / "consolidate_20261006_after_core"
    / "full_text_ledger.csv"
)
DEFAULT_OUTPUT = ROOT / "full_text" / "retrieval_runs" / "retrieve_20261006_figshare"
USER_AGENT = "EDA-RSL/1.0 (systematic-review legal OA retrieval)"
USABLE = {"verified", "probable_pending_human_review"}


def pdf_urls(article: dict[str, object]) -> list[str]:
    urls = []
    for file_record in article.get("files") or []:
        if not isinstance(file_record, dict):
            continue
        name = str(file_record.get("name") or "").casefold()
        mime_type = str(file_record.get("mime_type") or "").casefold()
        url = str(file_record.get("download_url") or "").strip()
        if (name.endswith(".pdf") or mime_type == "application/pdf") and legal_https(url) and url not in urls:
            urls.append(url)
    return urls


def retrieve_one(session: requests.Session, row: dict[str, str], output: Path,
                 timeout: float, delay: float) -> dict[str, str]:
    result = {field: "" for field in FIELDS}
    result.update(
        canonical_id=row["canonical_id"], doi=row["doi"], title=row["title"],
        source="figshare_public_article",
        attempted_at_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
    )
    try:
        response = session.post(
            f"{API}/articles/search", json={"search_for": row["title"], "limit": 10},
            timeout=(8, timeout),
        )
        if response.status_code != 200:
            result.update(status=f"figshare_http_{response.status_code}", notes="Figshare search failed.")
            return result
        matches = [item for item in response.json() if isinstance(item, dict) and exact_match(row, item)]
    except (requests.RequestException, ValueError, TypeError):
        result.update(status="figshare_lookup_error", notes="Figshare search failed.")
        return result
    if not matches:
        result.update(status="no_exact_figshare_record", notes="Figshare returned no exact DOI/title match.")
        return result
    urls = []
    license_name = ""
    for match in matches:
        time.sleep(delay)
        try:
            response = session.get(f"{API}/articles/{match['id']}", timeout=(8, timeout))
            if response.status_code != 200:
                continue
            article = response.json()
        except (requests.RequestException, ValueError, TypeError, KeyError):
            continue
        license_record = article.get("license") or {}
        if isinstance(license_record, dict):
            license_name = str(license_record.get("name") or "")
        for url in pdf_urls(article):
            if url not in urls:
                urls.append(url)
    if not urls:
        result.update(
            status="exact_figshare_record_no_pdf",
            notes="Figshare indexed an exact public article but exposed no PDF file.",
        )
        return result
    for url in urls:
        try:
            response = session.get(url, timeout=(8, timeout), allow_redirects=True)
        except requests.RequestException:
            continue
        if response.status_code != 200 or not legal_https(response.url) or not valid_pdf(response.content):
            continue
        data = response.content
        target = output / "pdfs" / f"{row['canonical_id']}.pdf"
        target.write_bytes(data)
        result.update(
            candidate_url=url, final_url=response.url, http_status="200",
            content_type=response.headers.get("content-type", ""), license=license_name,
            version="unknown", file_path=str(target.relative_to(ROOT)),
            size_bytes=str(len(data)), sha256=hashlib.sha256(data).hexdigest(),
            status="retrieved_pending_bibliographic_validation",
            notes="Retrieved from an exact public Figshare article; validation remains pending.",
        )
        return result
    result.update(
        candidate_url=urls[0], status="figshare_pdf_not_retrieved",
        notes="Figshare exposed PDF files, but none served a structurally valid PDF.",
    )
    return result


def run(ledger: Path, output: Path, timeout: float = 30,
        delay: float = 1.1) -> dict[str, object]:
    with ledger.open(encoding="utf-8", newline="") as handle:
        rows = [row for row in csv.DictReader(handle) if row["retrieval_state"] not in USABLE]
    output.mkdir(parents=True, exist_ok=False)
    (output / "pdfs").mkdir()
    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT
    results = []
    for row in rows:
        results.append(retrieve_one(session, row, output, timeout, delay))
        time.sleep(delay)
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
        "ledger_sha256": sha256(ledger), "queries": len(rows), "delay_seconds": delay,
        "status_counts": dict(sorted(counts.items())), "log_sha256": sha256(log),
        "method": "Public Figshare title search with exact DOI/title matching and PDF validation",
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
    parser.add_argument("--delay", type=float, default=1.1)
    args = parser.parse_args()
    if args.timeout <= 0 or args.delay < 1:
        parser.error("timeout must be positive and Figshare delay must be at least 1 second")
    rooted = lambda path: path if path.is_absolute() else ROOT / path
    print(json.dumps(
        run(rooted(args.ledger), rooted(args.output_dir), args.timeout, args.delay),
        ensure_ascii=False,
    ))


if __name__ == "__main__":
    main()
