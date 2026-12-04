"""Retrieve PMC open-access PDFs after a user completes the browser reCAPTCHA."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import requests
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import sync_playwright

from retrieve_openalex_full_text import FIELDS, ROOT, valid_pdf


DEFAULT_INPUT = ROOT / "full_text/retrieval_runs/retrieve_20261001_europe_pmc_oa/pdf_retrieval_log.csv"
DEFAULT_OUTPUT = ROOT / "full_text/retrieval_runs/retrieve_20261001_pmc_after_captcha"
PMC_PATTERN = re.compile(r"/articles/(PMC\d+)", re.I)
PDF_META_PATTERN = re.compile(r'<meta\s+name="citation_pdf_url"\s+content="([^"]+)"', re.I)
USER_AGENT = "EDA-RSL/1.0 (systematic-review legal open-access retrieval)"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pmc_pdf_url(pmcid: str, timeout: float) -> str:
    response = requests.get(
        f"https://pmc.ncbi.nlm.nih.gov/articles/{pmcid}/",
        headers={"User-Agent": USER_AGENT}, timeout=(8, timeout),
    )
    if response.status_code != 200:
        return ""
    match = PDF_META_PATTERN.search(response.text)
    return match.group(1) if match else ""


def run(input_log: Path, output: Path, storage_state: Path, timeout: float = 60,
        canonical_id: str = "") -> dict[str, object]:
    with input_log.open(encoding="utf-8", newline="") as handle:
        rows = [row for row in csv.DictReader(handle) if row["status"] == "access_denied"]
    if canonical_id:
        rows = [row for row in rows if row["canonical_id"] == canonical_id]
    output.mkdir(parents=True, exist_ok=False)
    (output / "pdfs").mkdir()
    results = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        context = browser.new_context(storage_state=str(storage_state))
        for row in rows:
            record = {field: "" for field in FIELDS}
            record.update(
                canonical_id=row["canonical_id"], doi=row["doi"], title=row["title"],
                source="pmc_open_access_after_manual_captcha",
                candidate_url=row["candidate_url"], license=row.get("license", ""),
                version="publishedVersion",
                attempted_at_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            )
            match = PMC_PATTERN.search(row["candidate_url"])
            pdf_url = pmc_pdf_url(match.group(1), timeout) if match else ""
            if not pdf_url:
                record.update(status="pmc_pdf_url_not_found", notes="PMC article metadata did not expose citation_pdf_url.")
                results.append(record)
                continue
            try:
                response = context.request.get(pdf_url, timeout=int(timeout * 1000))
                data = response.body()
                record.update(final_url=response.url, http_status=str(response.status),
                              content_type=response.headers.get("content-type", ""))
            except PlaywrightError as error:
                record.update(status="network_error", notes=type(error).__name__)
                results.append(record)
                continue
            if response.status != 200 or not valid_pdf(data):
                record.update(status="not_pdf", size_bytes=str(len(data)),
                              notes="PMC response was not a structurally valid PDF.")
                results.append(record)
                continue
            target = output / "pdfs" / f"{row['canonical_id']}.pdf"
            target.write_bytes(data)
            record.update(
                status="retrieved_pending_bibliographic_validation",
                file_path=str(target.relative_to(ROOT)), size_bytes=str(len(data)),
                sha256=hashlib.sha256(data).hexdigest(),
                notes="Retrieved from PMC after user-completed reCAPTCHA; bibliographic validation remains pending.",
            )
            results.append(record)
        context.close()
        browser.close()
    log = output / "pdf_retrieval_log.csv"
    with log.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, FIELDS)
        writer.writeheader()
        writer.writerows(results)
    counts = Counter(row["status"] for row in results)
    manifest = {
        "run_id": output.name, "completed_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "input_log_sha256": sha256(input_log), "candidates": len(rows),
        "status_counts": dict(sorted(counts.items())), "log_sha256": sha256(log),
        "method": "Official PMC OA PDF after manual user reCAPTCHA; no CAPTCHA automation",
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-log", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--storage-state", type=Path, required=True)
    parser.add_argument("--timeout", type=float, default=60)
    parser.add_argument("--canonical-id", default="")
    args = parser.parse_args()
    rooted = lambda path: path if path.is_absolute() else ROOT / path
    print(json.dumps(run(rooted(args.input_log), rooted(args.output_dir), args.storage_state,
                         args.timeout, args.canonical_id), ensure_ascii=False))


if __name__ == "__main__":
    main()
