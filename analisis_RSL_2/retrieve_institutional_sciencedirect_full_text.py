"""Retrieve ScienceDirect PDFs through Universidad Distrital institutional access."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright

from retrieve_openalex_full_text import FIELDS, ROOT, valid_pdf


DEFAULT_CORPUS = ROOT / "enrichment_runs/enrich_20260916_v22_candidate_sjr2025/enriched_records.csv"
DEFAULT_VALIDATION = ROOT / "full_text/validation_runs/validate_20260930_local_pdfs_after_ieee_retry/full_text_validation.csv"
DEFAULT_OUTPUT = ROOT / "full_text/retrieval_runs/retrieve_20260930_sciencedirect_institutional_pii"
HOST = "www-sciencedirect-com.bdigital.udistrital.edu.co"
CHROME_PDF_VIEWER = "chrome-extension://mhjfbmdgcfjbbpaeojofohoefgiehjai/"
PII_PATTERN = re.compile(r"/pii/([A-Z0-9]+)", re.I)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def sciencedirect_pii(row: dict[str, str]) -> str:
    if row.get("sciencedirect_pii", "").strip():
        return row["sciencedirect_pii"].strip()
    for field in ("pdf_url", "url", "doi_url"):
        match = PII_PATTERN.search(row.get(field, ""))
        if match:
            return match.group(1)
    return ""


def candidates(corpus: Path, validation: Path) -> list[dict[str, str]]:
    with validation.open(encoding="utf-8", newline="") as handle:
        verified = {row["canonical_id"] for row in csv.DictReader(handle)
                    if row["validation_status"] in {"verified", "probable"}}
    with corpus.open(encoding="utf-8", newline="") as handle:
        rows = []
        for row in csv.DictReader(handle):
            pii = sciencedirect_pii(row)
            if (row.get("doi", "").startswith("10.1016/") and pii
                    and row["canonical_id"] not in verified):
                row["sciencedirect_pii"] = pii
                rows.append(row)
    return sorted(rows, key=lambda row: (row.get("year", "9999"), row["canonical_id"]))


def base_record(row: dict[str, str]) -> dict[str, str]:
    record = {field: "" for field in FIELDS}
    landing = f"https://{HOST}/science/article/pii/{row['sciencedirect_pii']}"
    record.update({
        "canonical_id": row["canonical_id"], "doi": row["doi"], "title": row["title"],
        "source": "sciencedirect_institutional_proxy", "candidate_url": landing,
        "version": "publishedVersion",
        "attempted_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    })
    return record


def is_chrome_pdf_viewer_frame(url: str) -> bool:
    return url.casefold().startswith(CHROME_PDF_VIEWER)


def official_pdf_url(landing_url: str, href: str) -> str:
    return urljoin(landing_url, href)


def retrieve(context, page, row: dict[str, str], output: Path, timeout_ms: int) -> dict[str, str]:
    record = base_record(row)
    target = output / "pdfs" / f"{row['canonical_id']}.pdf"
    if target.exists():
        data = target.read_bytes()
        if valid_pdf(data):
            record.update(
                status="retrieved_subscription", http_status="200", content_type="application/pdf",
                final_url=f"https://www.sciencedirect.com/science/article/pii/{row['sciencedirect_pii']}/pdfft",
                file_path=str(target.relative_to(ROOT)), size_bytes=str(len(data)),
                sha256=hashlib.sha256(data).hexdigest(),
                notes="Preexisting official Chrome PDF viewer download; bibliographic validation remains pending.",
            )
            return record
    try:
        page.goto(record["candidate_url"], wait_until="domcontentloaded", timeout=timeout_ms)
    except PlaywrightError:
        pass
    try:
        page.wait_for_load_state("domcontentloaded", timeout=timeout_ms)
    except PlaywrightError:
        pass
    if "login.microsoftonline.com" in page.url.casefold():
        record.update(status="authentication_required", final_url=page.url,
                      notes="Institutional SSO/MFA requires manual completion.")
        return record

    body = ""
    try:
        body = page.locator("body").inner_text(timeout=3_000).casefold()
    except PlaywrightError:
        pass
    if "too many requests" in body or "unusual traffic" in body:
        record.update(status="publisher_rate_limited", final_url=page.url,
                      notes="ScienceDirect temporarily restricted requests.")
        return record

    pii = row["sciencedirect_pii"]
    try:
        link = page.locator(f"a[href*='/science/article/pii/{pii}/pdfft']").first
        link.wait_for(state="attached", timeout=min(timeout_ms, 10_000))
    except PlaywrightError:
        record.update(status="subscription_access_denied", final_url=page.url,
                      notes="ScienceDirect did not expose the official View PDF link.")
        return record
    try:
        href = link.get_attribute("href")
        if not href:
            record.update(status="institutional_pdf_not_received", final_url=page.url,
                          notes="The official View PDF link had no destination URL.")
            return record
        popup = context.new_page()
        popup.goto(official_pdf_url(page.url, href), wait_until="commit", timeout=timeout_ms)
        viewer_frame = None
        for _ in range(max(1, timeout_ms // 500)):
            viewer_frame = next(
                (frame for frame in popup.frames if is_chrome_pdf_viewer_frame(frame.url)), None
            )
            if viewer_frame:
                break
            popup.wait_for_timeout(500)
        if viewer_frame is None:
            final_url = popup.url
            if "cra_js_challenge" in final_url.casefold():
                record.update(
                    status="publisher_access_challenge",
                    final_url=final_url,
                    notes="ScienceDirect redirected the official PDF window to its CRA browser challenge.",
                )
            else:
                record.update(
                    status="institutional_pdf_not_received",
                    final_url=final_url,
                    notes="The official View PDF window did not expose the Chrome PDF viewer.",
                )
            return record
        with popup.expect_download(timeout=timeout_ms) as download_info:
            viewer_frame.get_by_label("Download", exact=True).click()
        download = download_info.value
        download.save_as(str(target))
        failure = download.failure()
        if failure:
            record.update(status="download_failed", notes=failure)
            return record
    except (PlaywrightError, PlaywrightTimeoutError) as error:
        record.update(status="network_error", notes=type(error).__name__)
        return record
    finally:
        if "popup" in locals() and not popup.is_closed():
            popup.close()

    data = target.read_bytes()
    if not valid_pdf(data):
        record.update(status="not_pdf", size_bytes=str(len(data)),
                      notes="Chrome PDF viewer download is not a structurally valid PDF.")
        return record
    record.update(
        status="retrieved_subscription", http_status="200", content_type="application/pdf",
        final_url=f"https://www.sciencedirect.com/science/article/pii/{pii}/pdfft",
        file_path=str(target.relative_to(ROOT)),
        size_bytes=str(len(data)), sha256=hashlib.sha256(data).hexdigest(),
        notes="Retrieved with the official Chrome PDF viewer Download control through Universidad Distrital institutional access; bibliographic validation remains pending.",
    )
    return record


def run(corpus: Path, validation: Path, output: Path, storage_state: Path | None,
         timeout: float, limit: int | None = None, offset: int = 0,
         delay: float = 0, resume_partial: bool = False,
         user_data_dir: Path | None = None,
         cdp_endpoint: str | None = None) -> dict[str, object]:
    rows = candidates(corpus, validation)
    rows = rows[offset:]
    if limit is not None:
        rows = rows[:limit]
    queue_candidates = len(rows)
    output.mkdir(parents=True, exist_ok=resume_partial)
    (output / "pdfs").mkdir(exist_ok=resume_partial)
    log = output / "pdf_retrieval_log.csv"
    results = []
    if resume_partial and log.exists():
        with log.open(encoding="utf-8", newline="") as handle:
            results = list(csv.DictReader(handle))
        completed = {row["canonical_id"] for row in results}
        rows = [row for row in rows if row["canonical_id"] not in completed]

    def write_progress() -> None:
        with log.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, FIELDS)
            writer.writeheader()
            writer.writerows(results)

    pending = []
    for row in rows:
        target = output / "pdfs" / f"{row['canonical_id']}.pdf"
        if target.exists() and valid_pdf(target.read_bytes()):
            results.append(retrieve(None, None, row, output, int(timeout * 1000)))
        else:
            pending.append(row)
    rows = pending
    write_progress()

    if rows:
        with sync_playwright() as playwright:
            browser = None
            close_context = True
            if cdp_endpoint:
                browser = playwright.chromium.connect_over_cdp(cdp_endpoint)
                if not browser.contexts:
                    raise RuntimeError("The CDP browser did not expose a default context.")
                context = browser.contexts[0]
                close_context = False
            elif user_data_dir:
                context = playwright.chromium.launch_persistent_context(
                    str(user_data_dir), channel="chrome", headless=False, accept_downloads=True
                )
            else:
                browser = playwright.chromium.launch(headless=False)
                context = browser.new_context(storage_state=str(storage_state), accept_downloads=True)
            page = context.new_page()
            for row in rows:
                try:
                    result = retrieve(context, page, row, output, int(timeout * 1000))
                except Exception as error:
                    result = base_record(row)
                    result.update(status="unexpected_error", notes=type(error).__name__)
                results.append(result)
                write_progress()
                if result["status"] in {
                    "authentication_required", "publisher_access_challenge", "publisher_rate_limited"
                }:
                    break
                if delay:
                    page.wait_for_timeout(int(delay * 1000))
            page.close()
            if close_context:
                context.close()
            if browser and not cdp_endpoint:
                browser.close()
    write_progress()
    counts = Counter(row["status"] for row in results)
    manifest = {
        "run_id": output.name, "completed_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "corpus_path": str(corpus.relative_to(ROOT)), "corpus_sha256": sha256(corpus),
        "queue_candidates": queue_candidates, "attempts_completed": len(results),
        "queue_offset": offset, "delay_seconds": delay,
        "status_counts": dict(sorted(counts.items())), "log_sha256": sha256(log),
        "institutional_entry": f"https://{HOST}/search/advanced",
        "method": "Official View PDF link through Universidad Distrital ScienceDirect access; no credential, MFA, or CAPTCHA automation",
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=DEFAULT_CORPUS)
    parser.add_argument("--validation", type=Path, default=DEFAULT_VALIDATION)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    session = parser.add_mutually_exclusive_group(required=True)
    session.add_argument("--storage-state", type=Path)
    session.add_argument("--user-data-dir", type=Path)
    session.add_argument("--cdp-endpoint")
    parser.add_argument("--timeout", type=float, default=60)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--delay", type=float, default=0)
    parser.add_argument("--resume-partial", action="store_true")
    args = parser.parse_args()
    if (args.timeout <= 0 or args.offset < 0 or args.delay < 0
            or (args.limit is not None and args.limit <= 0)):
        parser.error("timeout/limit must be positive; offset/delay cannot be negative")
    rooted = lambda path: path if path.is_absolute() else ROOT / path
    manifest = run(
        rooted(args.corpus), rooted(args.validation), rooted(args.output_dir), args.storage_state,
        args.timeout, args.limit, args.offset, args.delay, args.resume_partial, args.user_data_dir,
        args.cdp_endpoint,
    )
    print(json.dumps({"queue_candidates": manifest["queue_candidates"],
                      "status_counts": manifest["status_counts"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
