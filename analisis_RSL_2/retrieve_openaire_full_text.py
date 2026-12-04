"""Retrieve legal open-access repository PDFs indexed by OpenAIRE."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import requests

from retrieve_lareferencia_full_text import legal_https, repository_pdf_urls
from retrieve_openalex_full_text import FIELDS, ROOT, valid_pdf


API = "https://api.openaire.eu/search/publications"
DEFAULT_LEDGER = (
    ROOT / "full_text" / "ledger_runs" / "consolidate_20261005_after_institutional_retries"
    / "full_text_ledger.csv"
)
DEFAULT_OUTPUT = ROOT / "full_text" / "retrieval_runs" / "retrieve_20261005_openaire"
USER_AGENT = "EDA-RSL/1.0 (systematic-review legal repository retrieval)"
USABLE = {"verified", "probable_pending_human_review"}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def as_list(value):
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def field_value(value) -> str:
    if isinstance(value, dict):
        return str(value.get("$") or "")
    return str(value or "")


def record_doi(record: dict[str, object]) -> str:
    for pid in as_list(record.get("pid")):
        if isinstance(pid, dict) and str(pid.get("@classid", "")).casefold() == "doi":
            return field_value(pid).casefold()
    return ""


def open_urls(record: dict[str, object]) -> list[str]:
    urls = []
    children = record.get("children") or {}
    for instance in as_list(children.get("instance") if isinstance(children, dict) else None):
        if not isinstance(instance, dict):
            continue
        access = instance.get("accessright") or {}
        if str(access.get("@classid", "")).casefold() != "open":
            continue
        resource = instance.get("webresource") or {}
        for url in as_list(resource.get("url") if isinstance(resource, dict) else None):
            candidate = field_value(url)
            if legal_https(candidate) and urlparse(candidate).netloc.casefold() not in {"doi.org", "dx.doi.org"}:
                if candidate not in urls:
                    urls.append(candidate)
    return urls


def response_records(payload: dict[str, object]) -> list[dict[str, object]]:
    response = payload.get("response") or {}
    results = response.get("results") or {} if isinstance(response, dict) else {}
    wrappers = as_list(results.get("result") if isinstance(results, dict) else None)
    records = []
    for wrapper in wrappers:
        try:
            records.append(wrapper["metadata"]["oaf:entity"]["oaf:result"])
        except (KeyError, TypeError):
            continue
    return records


def retrieve_pdf(session: requests.Session, row: dict[str, str], urls: list[str],
                 output: Path, timeout: float) -> dict[str, str]:
    result = {field: "" for field in FIELDS}
    result.update(
        canonical_id=row["canonical_id"], doi=row["doi"], title=row["title"],
        source="openaire_open_repository", attempted_at_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
    )
    if not urls:
        result.update(status="no_legal_oa_pdf_link", notes="OpenAIRE exposed no OPEN repository location.")
        return result
    for landing_url in urls:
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
                notes="Retrieved from an OPEN repository location indexed by OpenAIRE; bibliographic validation remains pending.",
            )
            return result
    result.update(
        candidate_url=urls[0], status="repository_no_pdf_link",
        notes="OpenAIRE exposed an OPEN location that did not serve a valid PDF.",
    )
    return result


def run(ledger: Path, output: Path, timeout: float = 120, batch_size: int = 50,
        delay: float = 2) -> dict[str, object]:
    with ledger.open(encoding="utf-8", newline="") as handle:
        rows = [row for row in csv.DictReader(handle) if row["retrieval_state"] not in USABLE]
    output.mkdir(parents=True, exist_ok=False)
    (output / "pdfs").mkdir()
    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT
    by_doi = {row["doi"].casefold(): row for row in rows if row["doi"]}
    indexed: dict[str, list[str]] = {}
    dois = list(by_doi)
    lookup_errors = 0
    for start in range(0, len(dois), batch_size):
        batch = dois[start:start + batch_size]
        try:
            response = session.get(
                API,
                params={"doi": ",".join(batch), "format": "json", "size": batch_size},
                timeout=(10, timeout),
            )
            response.raise_for_status()
            for record in response_records(response.json()):
                doi = record_doi(record)
                if doi in by_doi:
                    indexed[doi] = open_urls(record)
        except (requests.RequestException, ValueError, TypeError):
            lookup_errors += len(batch)
        time.sleep(delay)
    results = []
    for row in rows:
        if not row["doi"]:
            result = {field: "" for field in FIELDS}
            result.update(
                canonical_id=row["canonical_id"], title=row["title"],
                source="openaire_open_repository", status="no_doi_not_queried",
                attempted_at_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                notes="OpenAIRE batch lookup requires a persistent identifier; use manual title search.",
            )
            results.append(result)
            continue
        results.append(retrieve_pdf(session, row, indexed.get(row["doi"].casefold(), []), output, timeout))
    log = output / "pdf_retrieval_log.csv"
    with log.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, FIELDS)
        writer.writeheader()
        writer.writerows(results)
    counts = Counter(row["status"] for row in results)
    manifest = {
        "run_id": output.name,
        "completed_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "ledger_sha256": sha256(ledger), "doi_queries": len(dois),
        "batch_size": batch_size, "lookup_errors": lookup_errors,
        "status_counts": dict(sorted(counts.items())), "log_sha256": sha256(log),
        "method": "Batched DOI lookup in OpenAIRE followed by retrieval from locations marked OPEN",
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", type=Path, default=DEFAULT_LEDGER)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--timeout", type=float, default=120)
    parser.add_argument("--batch-size", type=int, default=50)
    parser.add_argument("--delay", type=float, default=2)
    args = parser.parse_args()
    if args.timeout <= 0 or not 1 <= args.batch_size <= 100 or args.delay < 0:
        parser.error("timeout must be positive, batch-size 1-100, and delay non-negative")
    rooted = lambda path: path if path.is_absolute() else ROOT / path
    print(json.dumps(
        run(rooted(args.ledger), rooted(args.output_dir), args.timeout, args.batch_size, args.delay),
        ensure_ascii=False,
    ))


if __name__ == "__main__":
    main()
