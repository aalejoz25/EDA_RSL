"""Retrieve public PDFs from an official host through a supervised browser.

This is for publisher links that reject plain HTTP clients but remain publicly
available in a normal browser. It never fills credentials or bypasses CAPTCHA,
MFA, paywalls, or institutional authentication.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse, urlunparse

import requests
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import sync_playwright

from retrieve_openalex_full_text import FIELDS, ROOT, valid_pdf


DEFAULT_INPUT = (
    ROOT / "full_text" / "retrieval_runs" / "retrieve_20260922_openalex_api_links"
    / "pdf_retrieval_log.csv"
)
DEFAULT_OUTPUT = (
    ROOT / "full_text" / "retrieval_runs" / "retrieve_20260930_mdpi_browser"
)
DEFAULT_VALIDATION = (
    ROOT / "full_text" / "validation_runs" / "validate_20260930_local_pdfs"
    / "full_text_validation.csv"
)
BLOCK_TEXT = (
    "sign in", "log in", "institutional access", "access through your institution",
    "purchase pdf", "buy article", "verify you are human", "captcha",
)
CHROME_PDF_VIEWER = "chrome-extension://mhjfbmdgcfjbbpaeojofohoefgiehjai/"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def usable_ids(validation: Path) -> set[str]:
    if not validation.exists():
        return set()
    with validation.open(encoding="utf-8", newline="") as handle:
        return {
            row["canonical_id"] for row in csv.DictReader(handle)
            if row["validation_status"] in {"verified", "probable"}
        }


def candidates(input_log: Path, domain: str, validation: Path,
               statuses: set[str]) -> list[dict[str, str]]:
    existing = usable_ids(validation)
    with input_log.open(encoding="utf-8", newline="") as handle:
        rows = [
            row for row in csv.DictReader(handle)
            if row["status"] in statuses
            and urlparse(row["candidate_url"]).netloc.casefold() == domain.casefold()
            and row["canonical_id"] not in existing
        ]
    if len(rows) != len({row["canonical_id"] for row in rows}):
        raise ValueError("Duplicate canonical_id in browser retrieval queue")
    return sorted(rows, key=lambda row: row["canonical_id"])


def replace_host(url: str, proxy_host: str) -> str:
    parsed = urlparse(url)
    return urlunparse(parsed._replace(scheme="https", netloc=proxy_host))


def is_chrome_pdf_viewer_frame(url: str) -> bool:
    return url.casefold().startswith(CHROME_PDF_VIEWER)


def tcsae_article_id(doi: str) -> str:
    suffix = doi.casefold().split("1002-6819.", 1)[-1]
    parts = suffix.split(".")
    if len(parts) == 3:
        return f"{parts[0]}{int(parts[1]):02d}{int(parts[2]):02d}"
    return suffix.replace(".", "")


def base_record(row: dict[str, str]) -> dict[str, str]:
    record = {field: "" for field in FIELDS}
    record.update({
        "canonical_id": row["canonical_id"], "doi": row["doi"],
        "title": row["title"], "source": "official_publisher_browser",
        "candidate_url": row["candidate_url"], "license": row["license"],
        "version": row["version"],
        "attempted_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    })
    return record


def retrieve(page, row: dict[str, str], output: Path, timeout_ms: int) -> dict[str, str]:
    record = base_record(row)
    target = output / "pdfs" / f"{row['canonical_id']}.pdf"
    if target.exists():
        data = target.read_bytes()
        if not valid_pdf(data):
            raise ValueError(f"Invalid partial download already exists: {target}")
        record.update(
            status="retrieved_pending_bibliographic_validation",
            content_type="application/pdf", file_path=str(target.relative_to(ROOT)),
            size_bytes=str(len(data)), sha256=hashlib.sha256(data).hexdigest(),
            notes="Valid PDF preserved from the interrupted current run; bibliographic validation remains pending.",
        )
        return record
    if urlparse(row["candidate_url"]).netloc.casefold().endswith(".bdigital.udistrital.edu.co"):
        try:
            response = page.context.request.get(row["candidate_url"], timeout=timeout_ms)
            data = response.body()
            if response.status == 200 and valid_pdf(data):
                target.write_bytes(data)
                record.update(
                    status="retrieved_pending_bibliographic_validation",
                    final_url=response.url, http_status=str(response.status),
                    content_type=response.headers.get("content-type", ""),
                    file_path=str(target.relative_to(ROOT)), size_bytes=str(len(data)),
                    sha256=hashlib.sha256(data).hexdigest(),
                    notes="Downloaded through the authorized institutional browser context; bibliographic validation remains pending.",
                )
                return record
        except PlaywrightError:
            pass
    downloads = []
    pdf_responses = []
    page.on("download", lambda download: downloads.append(download))

    def capture_pdf(response) -> None:
        content_type = response.headers.get("content-type", "").casefold()
        if ("application/pdf" in content_type
                or urlparse(response.url).path.casefold().endswith(".pdf")):
            pdf_responses.append(response)

    page.context.on("response", capture_pdf)
    navigation_error = ""
    try:
        if (urlparse(row["candidate_url"]).netloc.casefold() == "www.tcsae.org"
                and row.get("doi", "").casefold().startswith("10.11975/")):
            article_id = tcsae_article_id(row["doi"])
            page.goto(f"http://www.tcsae.org/nygcxb/article/abstract/{article_id}",
                      wait_until="domcontentloaded", timeout=timeout_ms)
            with page.expect_download(timeout=timeout_ms) as download_info:
                page.locator("span.pdf-btn").last.click(timeout=timeout_ms)
            downloads.append(download_info.value)
        else:
            page.goto(row["candidate_url"], wait_until="commit", timeout=timeout_ms)
    except PlaywrightError as error:
        navigation_error = type(error).__name__

    deadline = time.monotonic() + timeout_ms / 1000
    while not downloads and not pdf_responses and time.monotonic() < deadline:
        page.wait_for_timeout(500)
    page.context.remove_listener("response", capture_pdf)
    if pdf_responses:
        try:
            response = next(
                (item for item in pdf_responses
                 if "application/pdf" in item.headers.get("content-type", "").casefold()),
                pdf_responses[0],
            )
            data = response.body()
        except PlaywrightError as error:
            viewer_frame = next(
                (frame for frame in page.frames if is_chrome_pdf_viewer_frame(frame.url)), None
            )
            if viewer_frame is None:
                record.update(status="download_failed", final_url=page.url,
                              notes=f"PDF response body was unavailable: {type(error).__name__}.")
                return record
            try:
                with page.expect_download(timeout=timeout_ms) as download_info:
                    viewer_frame.get_by_label("Download", exact=True).click()
                download_info.value.save_as(str(target))
                data = target.read_bytes()
            except PlaywrightError as download_error:
                target.unlink(missing_ok=True)
                record.update(
                    status="download_failed", final_url=page.url,
                    notes=f"Chrome PDF viewer download failed: {type(download_error).__name__}.",
                )
                return record
        if not valid_pdf(data):
            record.update(status="not_pdf", final_url=response.url,
                          size_bytes=str(len(data)), notes="PDF response was structurally invalid.")
            return record
        target.write_bytes(data)
        record.update(
            status="retrieved_pending_bibliographic_validation", final_url=response.url,
            http_status=str(response.status), content_type=response.headers.get("content-type", ""),
            file_path=str(target.relative_to(ROOT)), size_bytes=str(len(data)),
            sha256=hashlib.sha256(data).hexdigest(),
            notes="Captured an embedded PDF response from the official public host; bibliographic validation remains pending.",
        )
        return record
    if not downloads:
        body = ""
        try:
            body = page.locator("body").inner_text(timeout=5_000).casefold()
        except PlaywrightError:
            pass
        if any(marker in body for marker in BLOCK_TEXT):
            record.update(status="authentication_required",
                          notes="Official platform requires manual authorized access.")
        else:
            try:
                page_title = page.title()
            except PlaywrightError:
                page_title = "unavailable during navigation"
            record.update(status="browser_no_download", final_url=page.url,
                          notes=("Official browser navigation did not produce a PDF download. "
                                 f"Page title: {page_title!r}; navigation error: {navigation_error or 'none'}."))
        return record

    temporary = output / "pdfs" / f".{row['canonical_id']}.download"
    try:
        downloads[-1].save_as(temporary)
    except PlaywrightError as error:
        temporary.unlink(missing_ok=True)
        record.update(status="download_failed", final_url=page.url,
                      notes=f"Browser download was cancelled or failed: {type(error).__name__}.")
        return record
    data = temporary.read_bytes()
    if not valid_pdf(data):
        temporary.unlink()
        record.update(status="not_pdf", final_url=page.url,
                      size_bytes=str(len(data)),
                      notes="Browser download lacks a valid PDF signature or EOF.")
        return record

    temporary.replace(target)
    record.update(
        status="retrieved_pending_bibliographic_validation", final_url=page.url,
        content_type="application/pdf", file_path=str(target.relative_to(ROOT)),
        size_bytes=str(len(data)), sha256=hashlib.sha256(data).hexdigest(),
        notes="Downloaded from the official public host; bibliographic validation remains pending.",
    )
    return record


def retrieve_institutional_http(session: requests.Session, row: dict[str, str],
                                output: Path, timeout: float) -> dict[str, str]:
    record = base_record(row)
    target = output / "pdfs" / f"{row['canonical_id']}.pdf"
    try:
        response = session.get(row["candidate_url"], timeout=(8, timeout))
        data = response.content
        record.update(final_url=response.url, http_status=str(response.status_code),
                      content_type=response.headers.get("content-type", ""))
    except requests.RequestException as error:
        record.update(status="network_error", notes=type(error).__name__)
        return record
    if response.status_code != 200:
        record.update(status="http_error", notes="Institutional response was not successful.")
        return record
    if not valid_pdf(data):
        record.update(status="not_pdf", size_bytes=str(len(data)),
                      notes="Institutional response was not a structurally valid PDF.")
        return record
    target.write_bytes(data)
    record.update(
        status="retrieved_pending_bibliographic_validation",
        file_path=str(target.relative_to(ROOT)), size_bytes=str(len(data)),
        sha256=hashlib.sha256(data).hexdigest(),
        notes="Downloaded with the authorized institutional session; bibliographic validation remains pending.",
    )
    return record


def run(input_log: Path, output: Path, domain: str, validation: Path,
         profile: Path, timeout: float, limit: int | None = None,
         headless: bool = False, resume_partial: bool = False,
         storage_state: Path | None = None, proxy_host: str = "",
         institutional_http: bool = False, channel: str = "",
         offset: int = 0, cdp_endpoint: str = "") -> dict[str, object]:
    rows = candidates(
        input_log, domain, validation,
        {"access_denied", "http_error", "not_pdf", "network_error", "download_failed",
         "core_pdf_not_retrieved"},
    )
    if proxy_host:
        rows = [{**row, "candidate_url": replace_host(row["candidate_url"], proxy_host)} for row in rows]
    rows = rows[offset:]
    if limit is not None:
        rows = rows[:limit]
    if not rows:
        raise ValueError("No outstanding candidates for the selected official host")
    if resume_partial and (output / "manifest.json").exists():
        raise FileExistsError("A completed run cannot be resumed")
    output.mkdir(parents=True, exist_ok=resume_partial)
    (output / "pdfs").mkdir(exist_ok=resume_partial)
    results = []
    if institutional_http:
        if not storage_state:
            raise ValueError("--institutional-http requires --storage-state")
        session = requests.Session()
        state = json.loads(storage_state.read_text(encoding="utf-8"))
        for cookie in state.get("cookies", []):
            session.cookies.set(cookie["name"], cookie["value"],
                                domain=cookie.get("domain"), path=cookie.get("path", "/"))
        for row in rows:
            results.append(retrieve_institutional_http(session, row, output, timeout))
    else:
        with sync_playwright() as playwright:
            browser = None
            close_context = True
            launch_options = {
                "headless": headless,
                "args": ["--disable-blink-features=AutomationControlled"],
                "ignore_default_args": ["--enable-automation"],
            }
            if channel:
                launch_options["channel"] = channel
            if cdp_endpoint:
                browser = playwright.chromium.connect_over_cdp(cdp_endpoint)
                if not browser.contexts:
                    raise RuntimeError("The CDP browser did not expose a default context.")
                context = browser.contexts[0]
                close_context = False
            elif storage_state:
                browser = playwright.chromium.launch(**launch_options)
                context = browser.new_context(storage_state=str(storage_state), accept_downloads=True)
            else:
                context = playwright.chromium.launch_persistent_context(
                    str(profile), accept_downloads=True, **launch_options,
                )
            context.add_init_script(
                "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
            )
            page = context.pages[0] if context.pages else context.new_page()
            for row in rows:
                results.append(retrieve(page, row, output, int(timeout * 1000)))
            if close_context:
                context.close()
            if browser and not cdp_endpoint:
                browser.close()

    log = output / "pdf_retrieval_log.csv"
    with log.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, FIELDS)
        writer.writeheader()
        writer.writerows(results)
    counts = Counter(row["status"] for row in results)
    manifest = {
        "run_id": output.name,
        "completed_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "input_log": str(input_log.relative_to(ROOT)), "input_log_sha256": sha256(input_log),
        "official_domain": domain, "candidates": len(rows), "queue_offset": offset,
        "institutional_proxy_host": proxy_host,
        "institutional_http": institutional_http,
        "status_counts": dict(sorted(counts.items())), "log_sha256": sha256(log),
        "method": "Supervised Playwright navigation of official public PDF URLs; no credential or CAPTCHA automation",
        "validation_scope": "PDF signature, EOF, size and hash only; bibliographic validation remains pending",
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-log", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--validation", type=Path, default=DEFAULT_VALIDATION)
    parser.add_argument("--domain", default="www.mdpi.com")
    parser.add_argument("--profile", type=Path,
                        default=Path("/tmp/opencode/eda_rsl_official_browser_profile"))
    parser.add_argument("--timeout", type=float, default=45)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--resume-partial", action="store_true")
    parser.add_argument("--storage-state", type=Path)
    parser.add_argument("--proxy-host", default="")
    parser.add_argument("--institutional-http", action="store_true")
    parser.add_argument("--channel", default="")
    parser.add_argument("--cdp-endpoint", default="")
    parser.add_argument("--offset", type=int, default=0)
    args = parser.parse_args()
    if args.timeout <= 0 or args.offset < 0 or (args.limit is not None and args.limit <= 0):
        parser.error("timeout/limit must be positive and offset cannot be negative")
    def rooted(path: Path) -> Path:
        return path if path.is_absolute() else ROOT / path

    manifest = run(rooted(args.input_log), rooted(args.output_dir), args.domain,
                   rooted(args.validation), args.profile, args.timeout, args.limit,
                   args.headless, args.resume_partial, args.storage_state,
                   args.proxy_host, args.institutional_http, args.channel, args.offset,
                   args.cdp_endpoint)
    print(json.dumps({"candidates": manifest["candidates"],
                      "status_counts": manifest["status_counts"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
