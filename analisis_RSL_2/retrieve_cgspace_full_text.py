"""Retrieve legal PDF candidates from the public CGIAR CGSpace API."""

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


API = "https://cgspace.cgiar.org/server/api"
DEFAULT_LEDGER = (
    ROOT / "full_text" / "ledger_runs" / "consolidate_20261006_after_core"
    / "full_text_ledger.csv"
)
DEFAULT_OUTPUT = ROOT / "full_text" / "retrieval_runs" / "retrieve_20261006_cgspace"
USER_AGENT = "EDA-RSL/1.0 (systematic-review legal OA retrieval)"
USABLE = {"verified", "probable_pending_human_review"}


def metadata_values(item: dict[str, object], *keys: str) -> list[str]:
    metadata = item.get("metadata") or {}
    values = []
    if not isinstance(metadata, dict):
        return values
    for key in keys:
        for record in metadata.get(key) or []:
            if isinstance(record, dict) and record.get("value"):
                values.append(str(record["value"]))
    return values


def match_record(item: dict[str, object]) -> dict[str, str]:
    titles = metadata_values(item, "dc.title", "dcterms.title")
    dois = metadata_values(item, "cg.identifier.doi", "dc.identifier.doi")
    return {
        "title": titles[0] if titles else str(item.get("name") or ""),
        "doi": dois[0] if dois else "",
    }


def original_bitstreams(session: requests.Session, item: dict[str, object],
                        timeout: float) -> list[dict[str, object]]:
    bundles_url = ((item.get("_links") or {}).get("bundles") or {}).get("href")
    if not legal_https(str(bundles_url or "")):
        return []
    response = session.get(str(bundles_url), timeout=(8, timeout))
    response.raise_for_status()
    bundles = response.json().get("_embedded", {}).get("bundles", [])
    bitstreams = []
    for bundle in bundles:
        if str(bundle.get("name") or "").upper() != "ORIGINAL":
            continue
        url = ((bundle.get("_links") or {}).get("bitstreams") or {}).get("href")
        if not legal_https(str(url or "")):
            continue
        response = session.get(str(url), timeout=(8, timeout))
        response.raise_for_status()
        for bitstream in response.json().get("_embedded", {}).get("bitstreams", []):
            name = str(bitstream.get("name") or "").casefold()
            mime_type = str(bitstream.get("mimeType") or "").casefold()
            content_url = ((bitstream.get("_links") or {}).get("content") or {}).get("href")
            if (name.endswith(".pdf") or mime_type == "application/pdf") and legal_https(str(content_url or "")):
                bitstreams.append({"url": str(content_url), "name": name})
    return bitstreams


def retrieve_one(session: requests.Session, row: dict[str, str], output: Path,
                 timeout: float, api: str = API,
                 source: str = "cgiar_cgspace") -> dict[str, str]:
    status_prefix = "cgspace" if source == "cgiar_cgspace" else "dspace"
    repository = "CGSpace" if source == "cgiar_cgspace" else source.replace("_", " ")
    result = {field: "" for field in FIELDS}
    result.update(
        canonical_id=row["canonical_id"], doi=row["doi"], title=row["title"],
        source=source, attempted_at_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
    )
    try:
        response = session.get(
            f"{api.rstrip('/')}/discover/search/objects",
            params={"query": f'"{row["title"].replace(chr(34), "")}"', "size": 10},
            timeout=(8, timeout),
        )
        if response.status_code != 200:
            result.update(status=f"{status_prefix}_http_{response.status_code}", notes=f"{repository} search failed.")
            return result
        objects = (
            response.json().get("_embedded", {}).get("searchResult", {})
            .get("_embedded", {}).get("objects", [])
        )
        items = [obj.get("_embedded", {}).get("indexableObject", {}) for obj in objects]
        matches = [item for item in items if item.get("type") == "item" and exact_match(row, match_record(item))]
    except (requests.RequestException, ValueError, TypeError):
        result.update(status=f"{status_prefix}_lookup_error", notes=f"{repository} search failed.")
        return result
    if not matches:
        result.update(status=f"no_exact_{status_prefix}_record", notes=f"{repository} returned no exact DOI/title match.")
        return result
    bitstreams = []
    try:
        for item in matches:
            bitstreams.extend(original_bitstreams(session, item, timeout))
    except (requests.RequestException, ValueError, TypeError):
        result.update(status=f"{status_prefix}_file_lookup_error", notes=f"Exact {repository} record found; file lookup failed.")
        return result
    if not bitstreams:
        result.update(
            status=f"exact_{status_prefix}_record_no_pdf",
            notes=f"{repository} indexed an exact item but exposed no public PDF bitstream.",
        )
        return result
    for bitstream in bitstreams:
        url = str(bitstream["url"])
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
            content_type=response.headers.get("content-type", ""), version="unknown",
            file_path=str(target.relative_to(ROOT)), size_bytes=str(len(data)),
            sha256=hashlib.sha256(data).hexdigest(), status="retrieved_pending_bibliographic_validation",
            notes="Retrieved from an exact CGSpace item; bibliographic validation remains pending.",
        )
        return result
    result.update(
        candidate_url=str(bitstreams[0]["url"]), status=f"{status_prefix}_pdf_not_retrieved",
        notes=f"{repository} exposed a PDF bitstream, but it did not serve a structurally valid PDF.",
    )
    return result


def run(ledger: Path, output: Path, timeout: float = 30,
        delay: float = 1.0, api: str = API,
        source: str = "cgiar_cgspace") -> dict[str, object]:
    with ledger.open(encoding="utf-8", newline="") as handle:
        rows = [row for row in csv.DictReader(handle) if row["retrieval_state"] not in USABLE]
    output.mkdir(parents=True, exist_ok=False)
    (output / "pdfs").mkdir()
    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT
    results = []
    for row in rows:
        results.append(retrieve_one(session, row, output, timeout, api, source))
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
        "api": api, "source": source,
        "method": "Exact-title/DOI lookup with public DSpace PDF bitstream validation",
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
    parser.add_argument("--api", default=API)
    parser.add_argument("--source", default="cgiar_cgspace")
    args = parser.parse_args()
    if args.timeout <= 0 or args.delay < 1:
        parser.error("timeout must be positive and CGSpace delay must be at least 1 second")
    rooted = lambda path: path if path.is_absolute() else ROOT / path
    print(json.dumps(
        run(rooted(args.ledger), rooted(args.output_dir), args.timeout, args.delay,
            args.api, args.source),
        ensure_ascii=False,
    ))


if __name__ == "__main__":
    main()
