"""Retrieve explicitly licensed PDF candidates from Internet Archive."""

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

from retrieve_core_full_text import exact_match, sha256
from retrieve_lareferencia_full_text import legal_https
from retrieve_openalex_full_text import FIELDS, ROOT, valid_pdf


SEARCH_API = "https://archive.org/advancedsearch.php"
METADATA_API = "https://archive.org/metadata"
DEFAULT_LEDGER = (
    ROOT / "full_text" / "ledger_runs" / "consolidate_20261006_after_agris_ecommons"
    / "full_text_ledger.csv"
)
DEFAULT_OUTPUT = ROOT / "full_text" / "retrieval_runs" / "retrieve_20261006_internet_archive"
USER_AGENT = "EDA-RSL/1.0 (systematic-review legal OA retrieval)"
USABLE = {"verified", "probable_pending_human_review"}
OPEN_LICENSE_MARKERS = (
    "creativecommons.org/licenses/", "creativecommons.org/publicdomain/",
    "rightsstatements.org/vocab/noc-",
)


def open_license(value: object) -> str:
    values = value if isinstance(value, list) else [value]
    for item in values:
        license_url = str(item or "").strip()
        if legal_https(license_url) and any(marker in license_url.casefold() for marker in OPEN_LICENSE_MARKERS):
            return license_url
    return ""


def pdf_files(metadata: dict[str, object]) -> list[str]:
    names = []
    for file_record in metadata.get("files") or []:
        if not isinstance(file_record, dict) or file_record.get("private") == "true":
            continue
        name = str(file_record.get("name") or "")
        file_format = str(file_record.get("format") or "").casefold()
        source = str(file_record.get("source") or "").casefold()
        if (name.casefold().endswith(".pdf") or "pdf" in file_format) and source != "derivative" and name not in names:
            names.append(name)
    return names


def retrieve_one(session: requests.Session, row: dict[str, str], output: Path,
                 timeout: float) -> dict[str, str]:
    result = {field: "" for field in FIELDS}
    result.update(
        canonical_id=row["canonical_id"], doi=row["doi"], title=row["title"],
        source="internet_archive_open_license",
        attempted_at_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
    )
    query_title = row["title"].replace('"', "")
    try:
        response = session.get(
            SEARCH_API,
            params={
                "q": f'title:("{query_title}")', "fl[]": ["identifier", "title"],
                "rows": 10, "output": "json",
            },
            timeout=(8, timeout),
        )
        if response.status_code != 200:
            result.update(status=f"internet_archive_http_{response.status_code}", notes="Internet Archive search failed.")
            return result
        documents = response.json().get("response", {}).get("docs", [])
        matches = [document for document in documents if isinstance(document, dict) and exact_match(row, document)]
    except (requests.RequestException, ValueError, TypeError):
        result.update(status="internet_archive_lookup_error", notes="Internet Archive search failed.")
        return result
    if not matches:
        result.update(
            status="no_exact_internet_archive_record",
            notes="Internet Archive returned no exact title match.",
        )
        return result
    licensed_files = []
    unlicensed_matches = 0
    for match in matches:
        identifier = str(match.get("identifier") or "")
        try:
            response = session.get(f"{METADATA_API}/{quote(identifier, safe='')}", timeout=(8, timeout))
            response.raise_for_status()
            metadata = response.json()
        except (requests.RequestException, ValueError, TypeError):
            continue
        license_url = open_license((metadata.get("metadata") or {}).get("licenseurl"))
        if not license_url:
            unlicensed_matches += 1
            continue
        for name in pdf_files(metadata):
            licensed_files.append((
                f"https://archive.org/download/{quote(identifier, safe='')}/{quote(name)}",
                license_url,
            ))
    if not licensed_files:
        status = "exact_internet_archive_record_without_open_license" if unlicensed_matches else "exact_internet_archive_record_no_pdf"
        result.update(
            status=status,
            notes="Exact Internet Archive records exposed no original PDF with an explicit open license.",
        )
        return result
    for url, license_url in licensed_files:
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
            content_type=response.headers.get("content-type", ""), license=license_url,
            version="unknown", file_path=str(target.relative_to(ROOT)),
            size_bytes=str(len(data)), sha256=hashlib.sha256(data).hexdigest(),
            status="retrieved_pending_bibliographic_validation",
            notes="Retrieved from an exact, explicitly licensed Internet Archive item; validation remains pending.",
        )
        return result
    result.update(
        candidate_url=licensed_files[0][0], license=licensed_files[0][1],
        status="internet_archive_pdf_not_retrieved",
        notes="An openly licensed PDF candidate did not serve a structurally valid PDF.",
    )
    return result


def run(ledger: Path, output: Path, timeout: float = 30,
        delay: float = 1.0) -> dict[str, object]:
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
        "method": "Internet Archive exact-title search restricted to explicit open licenses and original PDFs",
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
    parser.add_argument("--delay", type=float, default=1)
    args = parser.parse_args()
    if args.timeout <= 0 or args.delay < 1:
        parser.error("timeout must be positive and delay must be at least 1 second")
    rooted = lambda path: path if path.is_absolute() else ROOT / path
    print(json.dumps(
        run(rooted(args.ledger), rooted(args.output_dir), args.timeout, args.delay),
        ensure_ascii=False,
    ))


if __name__ == "__main__":
    main()
