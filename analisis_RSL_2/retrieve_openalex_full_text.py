"""Download public PDF candidates indexed by OpenAlex into a new, audited run.

The OpenAlex metadata API provides locations, not a guarantee that the URLs
return usable full text. This command never uses authenticated platform links.
"""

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
from urllib.parse import urlparse

import requests

from audit_full_text_availability import DEFAULT_CACHE, load_openalex_works


ROOT = Path(__file__).resolve().parent
DEFAULT_AUDIT = (
    ROOT / "full_text" / "audit_runs" / "audit_20260922_v22_dry_run"
    / "full_text_availability_audit.csv"
)
DEFAULT_OUTPUT = (
    ROOT / "full_text" / "retrieval_runs" / "retrieve_20260922_openalex_api_links"
)
RUNS = ROOT / "full_text" / "retrieval_runs"
FIELDS = (
    "canonical_id", "doi", "title", "source", "candidate_url", "final_url",
    "license", "version", "status", "http_status", "content_type", "file_path",
    "size_bytes", "sha256", "attempted_at_utc", "notes",
)
MAX_BYTES = 30 * 1024 * 1024
ID_PATTERN = re.compile(r"^ref_[a-z0-9]+$")
USER_AGENT = "EDA-RSL/1.0 (public full-text retrieval; scholarly research)"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def valid_pdf(data: bytes) -> bool:
    return len(data) >= 1024 and data[:1024].lstrip().startswith(b"%PDF-") and b"%%EOF" in data[-2048:]


def preexisting_pdf(canonical_id: str, output: Path) -> str:
    for candidate in sorted(RUNS.glob(f"*/pdfs/{canonical_id}.pdf")):
        if output not in candidate.parents and candidate.is_file():
            return str(candidate.relative_to(ROOT))
    return ""


def alternative_rows(audit_rows: list[dict[str, str]], prior_log: Path) -> list[dict[str, str]]:
    with prior_log.open(encoding="utf-8", newline="") as handle:
        failed = {row["canonical_id"] for row in csv.DictReader(handle)
                  if row["status"] not in {"already_present_unverified", "retrieved_pending_bibliographic_validation"}}
    _, works, _ = load_openalex_works(DEFAULT_CACHE)
    alternatives = []
    for row in audit_rows:
        if row["canonical_id"] not in failed:
            continue
        work = works.get(row["openalex_work_id"], {})
        for location in work.get("locations") or []:
            location = location or {}
            url = str(location.get("pdf_url") or "").strip()
            if (location.get("is_oa") and url and url != row["candidate_url"]
                    and urlparse(url).scheme == "https"):
                alternatives.append({**row, "candidate_url": url,
                                     "candidate_url_source": "openalex_alternate_oa_location",
                                     "candidate_license": str(location.get("license") or ""),
                                     "candidate_version": str(location.get("version") or "")})
                break
    return alternatives


def refresh_oa_landing(row: dict[str, str]) -> dict[str, str]:
    """Check the current public OpenAlex work API for a newly indexed OA PDF."""
    work_id = row["openalex_work_id"].strip()
    if not re.fullmatch(r"W\d+", work_id, re.I):
        return {**row, "candidate_url": "", "lookup_status": "no_openalex_work_id"}
    try:
        response = requests.get(
            f"https://api.openalex.org/works/{work_id}",
            headers={"User-Agent": USER_AGENT}, timeout=(8, 18),
        )
        if response.status_code != 200:
            return {**row, "candidate_url": "", "lookup_status": f"openalex_http_{response.status_code}"}
        work = response.json()
        for location in [work.get("best_oa_location") or {}, *(work.get("locations") or [])]:
            location = location or {}
            pdf_url = str(location.get("pdf_url") or "").strip()
            if location.get("is_oa") and urlparse(pdf_url).scheme == "https":
                return {**row, "candidate_url": pdf_url,
                        "candidate_url_source": "openalex_live_oa_location",
                        "candidate_license": str(location.get("license") or ""),
                        "candidate_version": str(location.get("version") or ""),
                        "lookup_status": "new_pdf_link"}
        return {**row, "candidate_url": "", "lookup_status": "no_pdf_link_from_api"}
    except (requests.RequestException, ValueError):
        return {**row, "candidate_url": "", "lookup_status": "openalex_network_error"}


def retrieve_one(row: dict[str, str], output: Path, timeout: float,
                 ignore_existing: bool = False) -> dict[str, str]:
    record = {field: "" for field in FIELDS}
    record.update({
        "canonical_id": row["canonical_id"],
        "doi": row["doi"],
        "title": row["title"],
        "source": row["candidate_url_source"],
        "candidate_url": row["candidate_url"],
        "license": row["candidate_license"],
        "version": row["candidate_version"],
        "attempted_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    })
    existing = None if ignore_existing else preexisting_pdf(row["canonical_id"], output)
    if existing:
        record.update(status="already_present_unverified", file_path=existing,
                      notes="Existing file preserved; bibliographic identity not verified in this run.")
        return record

    if row.get("lookup_status") and row["lookup_status"] != "new_pdf_link":
        record.update(status=row["lookup_status"],
                      notes="OpenAlex API did not expose a new public PDF URL.")
        return record

    url = row["candidate_url"].strip()
    if urlparse(url).scheme != "https":
        record.update(status="manual_review", notes="Only HTTPS public links are downloaded.")
        return record

    try:
        with requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=(8, timeout),
                          stream=True, allow_redirects=True) as response:
            record["http_status"] = str(response.status_code)
            record["content_type"] = response.headers.get("Content-Type", "")
            record["final_url"] = response.url
            if urlparse(response.url).scheme != "https":
                record.update(status="manual_review", notes="Redirected outside HTTPS.")
                return record
            if response.status_code in (401, 403):
                record.update(status="access_denied", notes="Access requires manual authorized retrieval.")
                return record
            if response.status_code != 200:
                record.update(status="http_error", notes="Public URL did not serve a PDF.")
                return record
            size_header = response.headers.get("Content-Length", "")
            if size_header.isdigit() and int(size_header) > MAX_BYTES:
                record.update(status="too_large", notes="Response exceeds 30 MiB size limit.")
                return record
            chunks: list[bytes] = []
            size = 0
            for chunk in response.iter_content(chunk_size=65536):
                size += len(chunk)
                if size > MAX_BYTES:
                    record.update(status="too_large", notes="Response exceeds 30 MiB size limit.")
                    return record
                chunks.append(chunk)
            data = b"".join(chunks)
            if not valid_pdf(data):
                record.update(status="not_pdf", notes="Content is HTML, truncated, or lacks a PDF signature and EOF.")
                return record
    except requests.RequestException as error:
        record.update(status="network_error", notes=type(error).__name__)
        return record

    target = output / "pdfs" / (row["canonical_id"] + ".pdf")
    with target.open("xb") as handle:
        handle.write(data)
    record.update(status="retrieved_pending_bibliographic_validation",
                  file_path=str(target.relative_to(ROOT)), size_bytes=str(len(data)),
                  sha256=hashlib.sha256(data).hexdigest(),
                  notes="PDF structure checked; DOI, title, license and completeness still require validation.")
    return record


def run(audit: Path, output: Path, workers: int = 4, timeout: float = 18,
        retry_alternatives_from: Path | None = None,
        refresh_oa_landings: bool = False) -> dict[str, object]:
    with audit.open(encoding="utf-8", newline="") as handle:
        rows = [row for row in csv.DictReader(handle)
                if row["audit_route"] in ({"openalex_oa_landing"} if refresh_oa_landings
                                          else {"openalex_best_pdf", "openalex_location_pdf"})
                and row["openalex_is_oa"] == "true"]
    if retry_alternatives_from:
        rows = alternative_rows(rows, retry_alternatives_from)
    if not rows or len({row["canonical_id"] for row in rows}) != len(rows):
        raise ValueError("Candidatos OpenAlex ausentes o canonical_id duplicados")
    if any(not ID_PATTERN.fullmatch(row["canonical_id"]) for row in rows):
        raise ValueError("canonical_id inseguro")
    output.mkdir(parents=True, exist_ok=False)
    (output / "pdfs").mkdir()
    if refresh_oa_landings:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            rows = list(pool.map(refresh_oa_landing, rows))
    results: list[dict[str, str]] = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        jobs = {pool.submit(retrieve_one, row, output, timeout): row for row in rows}
        for future in as_completed(jobs):
            try:
                results.append(future.result())
            except Exception as error:
                row = jobs[future]
                results.append({**{field: "" for field in FIELDS},
                                "canonical_id": row["canonical_id"], "doi": row["doi"],
                                "title": row["title"], "candidate_url": row["candidate_url"],
                                "status": "unexpected_error", "notes": type(error).__name__})
    results.sort(key=lambda row: row["canonical_id"])
    log_path = output / "pdf_retrieval_log.csv"
    with log_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, FIELDS)
        writer.writeheader()
        writer.writerows(results)
    counts = Counter(row["status"] for row in results)
    manifest = {
        "run_id": output.name,
        "completed_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "audit_path": str(audit.relative_to(ROOT)) if audit.is_relative_to(ROOT) else str(audit),
        "audit_sha256": sha256(audit),
        "candidates": len(rows),
        "status_counts": dict(sorted(counts.items())),
        "log_sha256": sha256(log_path),
        "method": (
            "Live OpenAlex work API lookup of OA landing pages, followed by public PDF GET when available"
            if refresh_oa_landings else
            "GET of public PDF URLs indexed by the cached OpenAlex API response; no OpenAlex content API key or platform login"
        ),
        "validation_scope": "PDF signature, EOF, size and hash only; bibliographic identity remains pending",
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path, default=DEFAULT_AUDIT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--retry-alternatives-from", type=Path)
    parser.add_argument("--refresh-oa-landings", action="store_true")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--timeout", type=float, default=18)
    args = parser.parse_args()
    if not 1 <= args.workers <= 4 or args.timeout <= 0:
        parser.error("Use 1-4 workers and a positive timeout")
    manifest = run(args.audit, args.output_dir, args.workers, args.timeout,
                   args.retry_alternatives_from, args.refresh_oa_landings)
    print(json.dumps({"candidates": manifest["candidates"], "status_counts": manifest["status_counts"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
