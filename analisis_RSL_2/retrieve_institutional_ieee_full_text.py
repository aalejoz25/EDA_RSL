"""Retrieve IEEE PDFs through the configured Universidad Distrital proxy.

The browser uses the existing local institutional profile. Authentication,
MFA, CAPTCHA, and consent remain manual and are never filled by this script.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse, urlunparse
from urllib.request import Request, urlopen

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import sync_playwright

from retrieve_openalex_full_text import FIELDS, ROOT, valid_pdf


DEFAULT_CORPUS = (
    ROOT / "enrichment_runs" / "enrich_20260916_v22_candidate_sjr2025"
    / "enriched_records.csv"
)
DEFAULT_VALIDATION = (
    ROOT / "full_text" / "validation_runs" / "validate_20260930_local_pdfs_after_mdpi"
    / "full_text_validation.csv"
)
DEFAULT_OUTPUT = (
    ROOT / "full_text" / "retrieval_runs" / "retrieve_20260930_ieee_institutional"
)
DEFAULT_PROFILE = ROOT / ".playwright_profiles" / "ieee"
PUBLIC_HOST = "ieeexplore.ieee.org"
INSTITUTIONAL_HOST = "ieeexplore-ieee-org.bdigital.udistrital.edu.co"
AUTH_MARKERS = (
    "login.microsoftonline.com", "microsoft sso", "iniciar sesión",
    "sign in to your account", "enter password",
)


def authenticate(profile: Path, timeout: float) -> bool:
    """Open the institutional entry and wait for the user to complete SSO/MFA."""
    entry = f"https://{INSTITUTIONAL_HOST}/Xplore/home.jsp"
    with sync_playwright() as playwright:
        context = playwright.chromium.launch_persistent_context(
            str(profile), headless=False, accept_downloads=True,
        )
        page = context.pages[0] if context.pages else context.new_page()
        try:
            page.goto(entry, wait_until="domcontentloaded", timeout=45_000)
        except PlaywrightError:
            pass
        print("Complete manually institutional SSO, MFA, consent, or CAPTCHA in the browser window.")
        deadline = time.monotonic() + timeout
        authenticated = False
        while time.monotonic() < deadline:
            if INSTITUTIONAL_HOST in page.url.casefold() and "microsoftonline.com" not in page.url.casefold():
                try:
                    authenticated = "ieee xplore" in page.title().casefold()
                except PlaywrightError:
                    authenticated = False
                if authenticated:
                    page.wait_for_timeout(2_000)
                    break
            page.wait_for_timeout(1_000)
        context.close()
    return authenticated


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def institutional_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.netloc.casefold() != PUBLIC_HOST:
        raise ValueError(f"Not an IEEE Xplore URL: {url}")
    return urlunparse(parsed._replace(netloc=INSTITUTIONAL_HOST, scheme="https"))


def ieee_pdf_url(row: dict[str, str], timeout: float = 20) -> str:
    """Return the official IEEE stamp URL, resolving an arnumber from DOI if needed."""
    exported = row.get("pdf_url", "")
    if exported and urlparse(exported).netloc.casefold() == PUBLIC_HOST:
        return exported
    arnumber = row.get("ieee_arnumber", "").strip()
    if not arnumber and row.get("doi", "").casefold().startswith("10.1109/"):
        request = Request(
            f"https://doi.org/{row['doi']}", method="HEAD",
            headers={"User-Agent": "EDA-RSL/1.0 (systematic-review full-text audit)"},
        )
        with urlopen(request, timeout=timeout) as response:
            match = re.search(r"/document/(\d+)", response.geturl())
        if match:
            arnumber = match.group(1)
    if not arnumber:
        return ""
    return f"https://{PUBLIC_HOST}/stamp/stamp.jsp?tp=&arnumber={arnumber}"


def verified_ids(validation: Path) -> set[str]:
    if not validation.exists():
        return set()
    with validation.open(encoding="utf-8", newline="") as handle:
        return {
            row["canonical_id"] for row in csv.DictReader(handle)
            if row["validation_status"] in {"verified", "probable"}
        }


def candidates(corpus: Path, validation: Path) -> list[dict[str, str]]:
    verified = verified_ids(validation)
    with corpus.open(encoding="utf-8", newline="") as handle:
        rows = []
        for row in csv.DictReader(handle):
            if row["canonical_id"] in verified:
                continue
            is_ieee = (
                row.get("doi", "").casefold().startswith("10.1109/")
                or bool(row.get("ieee_arnumber", "").strip())
                or urlparse(row.get("pdf_url", "")).netloc.casefold() == PUBLIC_HOST
            )
            if not is_ieee:
                continue
            try:
                pdf_url = ieee_pdf_url(row)
            except (OSError, TimeoutError):
                continue
            if pdf_url:
                row["pdf_url"] = pdf_url
                rows.append(row)
    if len(rows) != len({row["canonical_id"] for row in rows}):
        raise ValueError("Duplicate canonical_id in IEEE institutional queue")
    return sorted(rows, key=lambda row: (row.get("year", "9999"), row["canonical_id"]))


def base_record(row: dict[str, str]) -> dict[str, str]:
    record = {field: "" for field in FIELDS}
    record.update({
        "canonical_id": row["canonical_id"], "doi": row.get("doi", ""),
        "title": row["title"], "source": "ieee_xplore_institutional_proxy",
        "candidate_url": institutional_url(row["pdf_url"]),
        "version": "publishedVersion",
        "attempted_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    })
    return record


def retrieve(context, page, row: dict[str, str], output: Path,
             timeout_ms: int) -> dict[str, str]:
    record = base_record(row)
    target = output / "pdfs" / f"{row['canonical_id']}.pdf"
    if target.exists():
        data = target.read_bytes()
        if not valid_pdf(data):
            raise ValueError(f"Invalid partial download already exists: {target}")
        record.update(
            status="retrieved_subscription", content_type="application/pdf",
            file_path=str(target.relative_to(ROOT)), size_bytes=str(len(data)),
            sha256=hashlib.sha256(data).hexdigest(),
            notes="Valid institutional PDF preserved from the interrupted current run; bibliographic validation remains pending.",
        )
        return record
    observed_pdf_urls: list[str] = []

    def capture(response) -> None:
        content_type = response.headers.get("content-type", "").casefold()
        if "application/pdf" in content_type or ".pdf" in urlparse(response.url).path.casefold():
            observed_pdf_urls.append(response.url)

    page.on("response", capture)
    try:
        page.goto(record["candidate_url"], wait_until="commit", timeout=timeout_ms)
        deadline = time.monotonic() + min(timeout_ms / 1000, 8)
        while not observed_pdf_urls and time.monotonic() < deadline:
            page.wait_for_timeout(250)
    except PlaywrightError:
        pass
    finally:
        page.remove_listener("response", capture)

    current_url = page.url
    body = ""
    try:
        body = page.locator("body").inner_text(timeout=3_000).casefold()
    except PlaywrightError:
        pass
    if any(marker in current_url.casefold() or marker in body for marker in AUTH_MARKERS):
        record.update(status="authentication_required", final_url=current_url,
                      notes="Institutional SSO/MFA requires manual completion.")
        return record
    if "unusual traffic detected" in body or "error 418" in body:
        record.update(status="publisher_rate_limited", final_url=current_url,
                      notes="IEEE Xplore temporarily restricted automated requests (Error 418).")
        return record
    if "denied=" in current_url.casefold() or "denial.jsp" in current_url.casefold():
        record.update(status="subscription_access_denied", final_url=current_url,
                      notes="Universidad Distrital proxy authenticated, but IEEE denied this document under the subscription.")
        return record
    if not observed_pdf_urls:
        record.update(status="institutional_pdf_not_exposed", final_url=current_url,
                      notes="Institutional IEEE page did not expose a PDF response.")
        return record

    pdf_url = observed_pdf_urls[-1]
    try:
        response = context.request.get(pdf_url, timeout=timeout_ms)
        record["http_status"] = str(response.status)
        record["content_type"] = response.headers.get("content-type", "")
        record["final_url"] = pdf_url
        data = response.body()
    except PlaywrightError as error:
        record.update(status="network_error", notes=type(error).__name__)
        return record
    if response.status != 200:
        record.update(status="http_error", notes="Institutional PDF response was not successful.")
        return record
    if not valid_pdf(data):
        record.update(status="not_pdf", size_bytes=str(len(data)),
                      notes="Institutional response is not a structurally valid PDF.")
        return record

    target.write_bytes(data)
    record.update(
        status="retrieved_subscription", file_path=str(target.relative_to(ROOT)),
        size_bytes=str(len(data)), sha256=hashlib.sha256(data).hexdigest(),
        notes="Retrieved through Universidad Distrital institutional IEEE access; bibliographic validation remains pending.",
    )
    return record


def run(corpus: Path, validation: Path, output: Path, profile: Path,
         timeout: float, limit: int | None = None, headless: bool = False,
         storage_state: Path | None = None, resume_partial: bool = False,
         offset: int = 0, delay: float = 0) -> dict[str, object]:
    rows = candidates(corpus, validation)
    rows = rows[offset:]
    if limit is not None:
        rows = rows[:limit]
    if not rows:
        raise ValueError("No outstanding IEEE institutional candidates")
    if resume_partial and (output / "manifest.json").exists():
        raise FileExistsError("A completed run cannot be resumed")
    output.mkdir(parents=True, exist_ok=resume_partial)
    (output / "pdfs").mkdir(exist_ok=resume_partial)
    results = []
    with sync_playwright() as playwright:
        browser = None
        if storage_state:
            browser = playwright.chromium.launch(headless=headless)
            context = browser.new_context(storage_state=str(storage_state), accept_downloads=True)
        else:
            context = playwright.chromium.launch_persistent_context(
                str(profile), headless=headless, accept_downloads=True,
            )
        page = context.pages[0] if context.pages else context.new_page()
        for row in rows:
            result = retrieve(context, page, row, output, int(timeout * 1000))
            results.append(result)
            if result["status"] in {"authentication_required", "publisher_rate_limited"}:
                break
            if delay:
                page.wait_for_timeout(int(delay * 1000))
        context.close()
        if browser:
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
        "corpus_path": str(corpus.relative_to(ROOT)), "corpus_sha256": sha256(corpus),
        "validation_path": str(validation.relative_to(ROOT)),
        "institutional_entry": f"https://{INSTITUTIONAL_HOST}/Xplore/home.jsp",
        "queue_candidates": len(rows), "attempts_completed": len(results),
        "queue_offset": offset, "delay_seconds": delay,
        "status_counts": dict(sorted(counts.items())), "log_sha256": sha256(log),
        "method": "Visible Playwright browser with existing Universidad Distrital IEEE proxy profile; no credential, MFA, or CAPTCHA automation",
        "validation_scope": "PDF signature, EOF, size and hash only; bibliographic validation remains pending",
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=DEFAULT_CORPUS)
    parser.add_argument("--validation", type=Path, default=DEFAULT_VALIDATION)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--profile", type=Path, default=DEFAULT_PROFILE)
    parser.add_argument("--timeout", type=float, default=45)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--authenticate-only", action="store_true")
    parser.add_argument("--authentication-timeout", type=float, default=600)
    parser.add_argument("--storage-state", type=Path)
    parser.add_argument("--resume-partial", action="store_true")
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--delay", type=float, default=0)
    args = parser.parse_args()
    if (args.timeout <= 0 or args.offset < 0 or args.delay < 0
            or (args.limit is not None and args.limit <= 0)):
        parser.error("timeout/limit must be positive; offset/delay cannot be negative")
    if args.authenticate_only:
        print(json.dumps({"authenticated": authenticate(args.profile, args.authentication_timeout)}))
        return
    def rooted(path: Path | None) -> Path | None:
        if path is None or path.is_absolute():
            return path
        return ROOT / path

    manifest = run(rooted(args.corpus), rooted(args.validation), rooted(args.output_dir),
                   rooted(args.profile), args.timeout, args.limit, args.headless,
                   args.storage_state, args.resume_partial, args.offset, args.delay)
    print(json.dumps({"queue_candidates": manifest["queue_candidates"],
                      "attempts_completed": manifest["attempts_completed"],
                      "status_counts": manifest["status_counts"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
