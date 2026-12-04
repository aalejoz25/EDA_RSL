"""Retrieve legal open-access PDFs located by the Unpaywall API."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import requests

from retrieve_lareferencia_full_text import legal_https, repository_pdf_urls
from retrieve_openalex_full_text import FIELDS, ROOT, valid_pdf


API = "https://api.unpaywall.org/v2"
DEFAULT_LEDGER = (
    ROOT / "full_text" / "ledger_runs" / "consolidate_20261005_after_repository_aggregators"
    / "full_text_ledger.csv"
)
DEFAULT_OUTPUT = ROOT / "full_text" / "retrieval_runs" / "retrieve_20261005_unpaywall"
USABLE = {"verified", "probable_pending_human_review"}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def oa_locations(record: dict[str, object]) -> list[dict[str, str]]:
    if not record.get("is_oa"):
        return []
    locations = []
    raw = [record.get("best_oa_location"), *(record.get("oa_locations") or [])]
    for location in raw:
        if not isinstance(location, dict):
            continue
        for field in ("url_for_pdf", "url"):
            url = str(location.get(field) or "").strip()
            if legal_https(url) and all(item["url"] != url for item in locations):
                locations.append({
                    "url": url,
                    "license": str(location.get("license") or ""),
                    "version": str(location.get("version") or ""),
                    "host_type": str(location.get("host_type") or ""),
                })
    return locations


def download_location(session: requests.Session, location: dict[str, str],
                      timeout: float) -> tuple[bytes, str, str] | None:
    url = location["url"]
    try:
        response = session.get(url, timeout=(8, timeout), allow_redirects=True)
        if response.status_code == 200 and legal_https(response.url) and valid_pdf(response.content):
            return response.content, response.url, response.headers.get("content-type", "")
        candidates = repository_pdf_urls(session, url, timeout)
    except requests.RequestException:
        return None
    for candidate in candidates:
        try:
            response = session.get(candidate, timeout=(8, timeout), allow_redirects=True)
        except requests.RequestException:
            continue
        if response.status_code == 200 and legal_https(response.url) and valid_pdf(response.content):
            return response.content, response.url, response.headers.get("content-type", "")
    return None


def retrieve_one(session: requests.Session, row: dict[str, str], output: Path,
                 email: str, timeout: float) -> dict[str, str]:
    result = {field: "" for field in FIELDS}
    result.update(
        canonical_id=row["canonical_id"], doi=row["doi"], title=row["title"],
        source="unpaywall_oa_location", attempted_at_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
    )
    if not row["doi"]:
        result.update(status="no_doi_not_queried", notes="Unpaywall requires a DOI.")
        return result
    try:
        response = session.get(
            f"{API}/{row['doi']}", params={"email": email}, timeout=(8, timeout)
        )
        if response.status_code == 404:
            result.update(status="unpaywall_not_found", notes="Unpaywall has no record for this DOI.")
            return result
        response.raise_for_status()
        record = response.json()
    except (requests.RequestException, ValueError, TypeError):
        result.update(status="unpaywall_lookup_error", notes="Unpaywall lookup failed.")
        return result
    locations = oa_locations(record)
    if not locations:
        result.update(status="no_legal_oa_pdf_link", notes="Unpaywall reported no legal OA location.")
        return result
    for location in locations:
        downloaded = download_location(session, location, timeout)
        if not downloaded:
            continue
        data, final_url, content_type = downloaded
        target = output / "pdfs" / f"{row['canonical_id']}.pdf"
        target.write_bytes(data)
        result.update(
            candidate_url=location["url"], final_url=final_url, http_status="200",
            content_type=content_type, license=location["license"], version=location["version"],
            file_path=str(target.relative_to(ROOT)), size_bytes=str(len(data)),
            sha256=hashlib.sha256(data).hexdigest(),
            status="retrieved_pending_bibliographic_validation",
            notes="Retrieved from a legal OA location reported by Unpaywall; bibliographic validation remains pending.",
        )
        return result
    result.update(
        candidate_url=locations[0]["url"], license=locations[0]["license"],
        version=locations[0]["version"], status="oa_location_not_retrieved",
        notes="Unpaywall reported OA locations, but none served a structurally valid PDF.",
    )
    return result


def run(ledger: Path, output: Path, email: str, timeout: float = 30,
        delay: float = 0.25) -> dict[str, object]:
    with ledger.open(encoding="utf-8", newline="") as handle:
        rows = [row for row in csv.DictReader(handle) if row["retrieval_state"] not in USABLE]
    output.mkdir(parents=True, exist_ok=False)
    (output / "pdfs").mkdir()
    session = requests.Session()
    session.headers["User-Agent"] = "EDA-RSL/1.0 (systematic-review OA retrieval)"
    results = []
    for row in rows:
        results.append(retrieve_one(session, row, output, email, timeout))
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
        "contact_email_configured": True,
        "status_counts": dict(sorted(counts.items())), "log_sha256": sha256(log),
        "method": "Unpaywall DOI lookup followed by retrieval from legal HTTPS OA locations",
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
    parser.add_argument("--delay", type=float, default=0.25)
    args = parser.parse_args()
    email = os.environ.get("UNPAYWALL_EMAIL", "").strip()
    if not email or "@" not in email:
        parser.error("Set UNPAYWALL_EMAIL to a valid contact email")
    if args.timeout <= 0 or args.delay < 0:
        parser.error("timeout must be positive and delay cannot be negative")
    rooted = lambda path: path if path.is_absolute() else ROOT / path
    print(json.dumps(
        run(rooted(args.ledger), rooted(args.output_dir), email, args.timeout, args.delay),
        ensure_ascii=False,
    ))


if __name__ == "__main__":
    main()
