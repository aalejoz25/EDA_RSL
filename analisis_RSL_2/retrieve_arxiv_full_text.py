"""Retrieve legal PDF candidates from the arXiv API."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import time
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import requests

from retrieve_core_full_text import exact_match, sha256, title_variants
from retrieve_lareferencia_full_text import legal_https
from retrieve_openalex_full_text import FIELDS, ROOT, valid_pdf


API = "https://export.arxiv.org/api/query"
DEFAULT_LEDGER = (
    ROOT / "full_text" / "ledger_runs" / "consolidate_20261006_after_core"
    / "full_text_ledger.csv"
)
DEFAULT_OUTPUT = ROOT / "full_text" / "retrieval_runs" / "retrieve_20261006_arxiv"
USER_AGENT = "EDA-RSL/1.0 (systematic-review legal OA retrieval; contact via repository)"
USABLE = {"verified", "probable_pending_human_review"}
ATOM = "{http://www.w3.org/2005/Atom}"
ARXIV = "{http://arxiv.org/schemas/atom}"


def entries(payload: bytes) -> list[dict[str, object]]:
    root = ET.fromstring(payload)
    records = []
    for entry in root.findall(f"{ATOM}entry"):
        links = []
        for link in entry.findall(f"{ATOM}link"):
            links.append({key: value for key, value in link.attrib.items()})
        doi_node = entry.find(f"{ARXIV}doi")
        records.append({
            "title": entry.findtext(f"{ATOM}title", default=""),
            "doi": doi_node.text if doi_node is not None and doi_node.text else "",
            "links": links,
        })
    return records


def pdf_url(entry: dict[str, object]) -> str:
    for link in entry.get("links") or []:
        if not isinstance(link, dict) or link.get("title") != "pdf":
            continue
        url = str(link.get("href") or "").strip().replace("http://", "https://", 1)
        if legal_https(url):
            return url
    return ""


def retrieve_one(session: requests.Session, row: dict[str, str], output: Path,
                 timeout: float) -> dict[str, str]:
    result = {field: "" for field in FIELDS}
    result.update(
        canonical_id=row["canonical_id"], doi=row["doi"], title=row["title"],
        source="arxiv_api", attempted_at_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
    )
    primary_title = title_variants(row["title"])[-1].replace('"', "")
    try:
        response = session.get(
            API, params={"search_query": f'ti:"{primary_title}"', "start": 0, "max_results": 10},
            timeout=(8, timeout),
        )
        if response.status_code != 200:
            result.update(status=f"arxiv_http_{response.status_code}", notes="arXiv search failed.")
            return result
        matches = [entry for entry in entries(response.content) if exact_match(row, entry)]
    except (requests.RequestException, ET.ParseError, ValueError, TypeError):
        result.update(status="arxiv_lookup_error", notes="arXiv search failed.")
        return result
    if not matches:
        result.update(status="no_exact_arxiv_record", notes="arXiv returned no exact DOI/title match.")
        return result
    urls = [url for url in (pdf_url(entry) for entry in matches) if url]
    if not urls:
        result.update(status="exact_arxiv_record_no_pdf", notes="An exact arXiv record exposed no PDF URL.")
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
            content_type=response.headers.get("content-type", ""), version="submittedVersion",
            file_path=str(target.relative_to(ROOT)), size_bytes=str(len(data)),
            sha256=hashlib.sha256(data).hexdigest(), status="retrieved_pending_bibliographic_validation",
            notes="Retrieved from an exact arXiv record; bibliographic validation remains pending.",
        )
        return result
    result.update(
        candidate_url=urls[0], status="arxiv_pdf_not_retrieved",
        notes="arXiv exposed a PDF URL, but it did not serve a structurally valid PDF.",
    )
    return result


def run(ledger: Path, output: Path, timeout: float = 30,
        delay: float = 3.1) -> dict[str, object]:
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
        "method": "arXiv exact-title/DOI lookup with official PDF retrieval and validation",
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
    parser.add_argument("--delay", type=float, default=3.1)
    args = parser.parse_args()
    if args.timeout <= 0 or args.delay < 3:
        parser.error("timeout must be positive and arXiv delay must be at least 3 seconds")
    rooted = lambda path: path if path.is_absolute() else ROOT / path
    print(json.dumps(
        run(rooted(args.ledger), rooted(args.output_dir), args.timeout, args.delay),
        ensure_ascii=False,
    ))


if __name__ == "__main__":
    main()
