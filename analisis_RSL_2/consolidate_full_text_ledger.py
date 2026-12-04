"""Consolidate full-text routes, attempts, and validation for all corpus records."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parent
DEFAULT_CORPUS = ROOT / "ingestion_runs/ingest_20260914_v22_candidate/unique_records.csv"
DEFAULT_AUDIT = ROOT / "full_text/audit_runs/audit_20260922_v22_dry_run/full_text_availability_audit.csv"
DEFAULT_VALIDATION = ROOT / "full_text/validation_runs/validate_20260930_local_pdfs_after_ieee_retry/full_text_validation.csv"
DEFAULT_OUTPUT = ROOT / "full_text/ledger_runs/consolidate_20260930_after_ieee"
FIELDS = (
    "canonical_id", "doi", "title", "year", "primary_source", "sources",
    "audit_route", "candidate_url", "export_pdf_url", "source_url",
    "attempt_count", "attempt_statuses", "last_attempt_status", "last_attempt_at_utc",
    "local_pdf_count", "best_validation_status", "best_file_path", "best_sha256",
    "retrieval_state", "manual_action",
)
RANK = {"verified": 4, "probable": 3, "manual_review": 2, "invalid": 1}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def state(row: dict[str, str]) -> tuple[str, str]:
    status = row["best_validation_status"]
    if status == "verified":
        return "verified", "ready_for_elicit"
    if status == "probable":
        return "probable_pending_human_review", "confirm_document_identity_and_version"
    if status == "invalid":
        return "invalid_local_file", "retrieve_replacement_pdf"
    if int(row["attempt_count"]):
        return "attempted_not_retrieved", "continue_authorized_retrieval"
    route = row["audit_route"]
    if route == "export_pdf_url":
        return "unattempted_export_pdf", "open_official_platform_link"
    if route == "doi_landing_only":
        return "unattempted_doi", "resolve_doi_at_official_publisher"
    if route == "source_landing_only":
        return "unattempted_source_page", "resolve_source_record"
    if route == "no_document_route":
        return "no_document_route", "search_by_title_or_contact_author"
    return "unattempted_other_route", "review_candidate_route"


def rooted(path: Path) -> Path:
    return path if path.is_absolute() else ROOT / path


def run(corpus: Path, audit: Path, validation: Path, output: Path) -> dict[str, object]:
    with corpus.open(encoding="utf-8", newline="") as handle:
        corpus_rows = list(csv.DictReader(handle))
    with audit.open(encoding="utf-8", newline="") as handle:
        audit_rows = {row["canonical_id"]: row for row in csv.DictReader(handle)}
    attempts: dict[str, list[dict[str, str]]] = defaultdict(list)
    logs = sorted((ROOT / "full_text/retrieval_runs").glob("*/pdf_retrieval_log.csv"))
    for log in logs:
        with log.open(encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                attempts[row["canonical_id"]].append(row)
    validations: dict[str, list[dict[str, str]]] = defaultdict(list)
    with validation.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            validations[row["canonical_id"]].append(row)

    rows = []
    for source in corpus_rows:
        canonical_id = source["canonical_id"]
        route = audit_rows[canonical_id]
        tries = sorted(attempts[canonical_id], key=lambda item: item.get("attempted_at_utc", ""))
        documents = validations[canonical_id]
        best = max(documents, key=lambda item: RANK.get(item["validation_status"], 0)) if documents else {}
        row = {field: "" for field in FIELDS}
        row.update({
            "canonical_id": canonical_id, "doi": source.get("doi", ""),
            "title": source.get("title", ""), "year": source.get("year", ""),
            "primary_source": source.get("primary_source", ""), "sources": source.get("sources", ""),
            "audit_route": route["audit_route"], "candidate_url": route["candidate_url"],
            "export_pdf_url": route["export_pdf_url"], "source_url": route["source_url"],
            "attempt_count": str(len(tries)),
            "attempt_statuses": "; ".join(sorted({item["status"] for item in tries})),
            "last_attempt_status": tries[-1]["status"] if tries else "",
            "last_attempt_at_utc": tries[-1].get("attempted_at_utc", "") if tries else "",
            "local_pdf_count": str(len(documents)),
            "best_validation_status": best.get("validation_status", ""),
            "best_file_path": best.get("file_path", ""), "best_sha256": best.get("sha256", ""),
        })
        row["retrieval_state"], row["manual_action"] = state(row)
        rows.append(row)
    if len(rows) != 766 or len({row["canonical_id"] for row in rows}) != 766:
        raise ValueError("Consolidated ledger must contain exactly 766 unique records")
    output.mkdir(parents=True, exist_ok=False)
    ledger = output / "full_text_ledger.csv"
    with ledger.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    counts: dict[str, int] = defaultdict(int)
    for row in rows:
        counts[row["retrieval_state"]] += 1
    manifest = {
        "run_id": output.name, "completed_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "corpus_path": str(corpus.relative_to(ROOT)), "corpus_sha256": sha256(corpus),
        "audit_sha256": sha256(audit), "validation_sha256": sha256(validation),
        "retrieval_logs": len(logs), "records": len(rows),
        "state_counts": dict(sorted(counts.items())), "ledger_sha256": sha256(ledger),
        "limitation": "Retrieval state is separate from screening eligibility; probable documents require human confirmation.",
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=DEFAULT_CORPUS)
    parser.add_argument("--audit", type=Path, default=DEFAULT_AUDIT)
    parser.add_argument("--validation", type=Path, default=DEFAULT_VALIDATION)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    print(json.dumps(run(*(rooted(path) for path in (
        args.corpus, args.audit, args.validation, args.output_dir
    ))), ensure_ascii=False))


if __name__ == "__main__":
    main()
