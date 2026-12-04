"""Retrieve legal repository PDFs indexed by LA Referencia."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import time
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests

from retrieve_openalex_full_text import FIELDS, ROOT, valid_pdf


API = "https://www.lareferencia.info/vufind/api/v1/search"
DEFAULT_LEDGER = (
    ROOT / "full_text" / "ledger_runs" / "consolidate_20261005_after_institutional_retries"
    / "full_text_ledger.csv"
)
DEFAULT_OUTPUT = ROOT / "full_text" / "retrieval_runs" / "retrieve_20261005_lareferencia"
USER_AGENT = "EDA-RSL/1.0 (systematic-review legal repository retrieval)"
USABLE = {"verified", "probable_pending_human_review"}
BLOCKED_HOST_PARTS = ("sci-hub", "libgen")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalized_title(value: str) -> str:
    value = unicodedata.normalize("NFKD", value).casefold()
    return " ".join(re.findall(r"[a-z0-9]+", value))


def matching_record(title: str, records: list[dict[str, object]]) -> dict[str, object] | None:
    expected = normalized_title(title)
    return next(
        (record for record in records if normalized_title(str(record.get("title") or "")) == expected),
        None,
    )


class PdfLinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {key.casefold(): value or "" for key, value in attrs}
        if tag.casefold() == "meta" and values.get("name", "").casefold() == "citation_pdf_url":
            if values.get("content"):
                self.links.append(values["content"])
        if tag.casefold() == "a" and values.get("href"):
            path = urlparse(values["href"]).path.casefold()
            if path.endswith(".pdf") or "/pdf/" in path or path.endswith("/pdf"):
                self.links.append(values["href"])


def legal_https(url: str) -> bool:
    host = urlparse(url).netloc.casefold()
    return urlparse(url).scheme == "https" and not any(part in host for part in BLOCKED_HOST_PARTS)


def repository_pdf_urls(session: requests.Session, landing_url: str, timeout: float) -> list[str]:
    if not legal_https(landing_url):
        return []
    response = session.get(landing_url, timeout=(8, timeout), allow_redirects=True)
    if response.status_code != 200 or not legal_https(response.url):
        return []
    if valid_pdf(response.content):
        return [response.url]
    parser = PdfLinkParser()
    parser.feed(response.text)
    urls = []
    for link in parser.links:
        candidate = urljoin(response.url, link)
        if legal_https(candidate) and candidate not in urls:
            urls.append(candidate)
    return urls[:5]


def retrieve_one(session: requests.Session, row: dict[str, str], output: Path,
                 timeout: float) -> dict[str, str]:
    result = {field: "" for field in FIELDS}
    result.update(
        canonical_id=row["canonical_id"], doi=row["doi"], title=row["title"],
        source="lareferencia_repository", attempted_at_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
    )
    queries = [row["doi"]] if row["doi"] else []
    queries.append(row["title"])
    match = None
    for query in queries:
        try:
            response = session.get(
                API, params={"lookfor": query, "type": "AllFields", "limit": 10},
                timeout=(8, timeout),
            )
            response.raise_for_status()
            match = matching_record(row["title"], response.json().get("records") or [])
        except (requests.RequestException, ValueError, TypeError):
            result.update(status="repository_lookup_error", notes="LA Referencia lookup failed.")
            return result
        if match:
            break
    if not match:
        result.update(status="no_repository_match", notes="LA Referencia returned no exact title match.")
        return result
    landing_urls = [str(item.get("url") or "") for item in match.get("urls") or [] if isinstance(item, dict)]
    for landing_url in landing_urls:
        try:
            pdf_urls = repository_pdf_urls(session, landing_url, timeout)
        except requests.RequestException:
            continue
        for pdf_url in pdf_urls:
            try:
                response = session.get(pdf_url, timeout=(8, timeout), allow_redirects=True)
            except requests.RequestException:
                continue
            data = response.content
            if response.status_code != 200 or not legal_https(response.url) or not valid_pdf(data):
                continue
            target = output / "pdfs" / f"{row['canonical_id']}.pdf"
            target.write_bytes(data)
            result.update(
                candidate_url=landing_url, final_url=response.url, http_status="200",
                content_type=response.headers.get("content-type", ""),
                file_path=str(target.relative_to(ROOT)), size_bytes=str(len(data)),
                sha256=hashlib.sha256(data).hexdigest(),
                status="retrieved_pending_bibliographic_validation",
                notes="Retrieved from a repository indexed by LA Referencia; bibliographic validation remains pending.",
            )
            return result
    result.update(
        candidate_url=next(iter(landing_urls), ""), status="repository_no_pdf_link",
        notes="An exact repository record was found but did not expose a valid PDF.",
    )
    return result


def run(ledger: Path, output: Path, timeout: float = 30, delay: float = 0.5) -> dict[str, object]:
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
    manifest = {
        "run_id": output.name,
        "completed_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "ledger_sha256": sha256(ledger), "queries": len(rows),
        "status_counts": dict(sorted(counts.items())), "log_sha256": sha256(log),
        "method": "Exact-title LA Referencia lookup followed by HTTPS repository retrieval",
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
    parser.add_argument("--delay", type=float, default=0.5)
    args = parser.parse_args()
    if args.timeout <= 0 or args.delay < 0:
        parser.error("timeout must be positive and delay cannot be negative")
    rooted = lambda path: path if path.is_absolute() else ROOT / path
    print(json.dumps(run(rooted(args.ledger), rooted(args.output_dir), args.timeout, args.delay), ensure_ascii=False))


if __name__ == "__main__":
    main()
