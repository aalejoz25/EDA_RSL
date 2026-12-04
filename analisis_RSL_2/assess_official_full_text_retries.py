"""Assess which missing full texts justify another official-source attempt."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parent
DEFAULT_MISSING = (
    ROOT / "full_text/missing_reports/missing_20261009_after_official_retry"
    / "missing_references_by_database.csv"
)
DEFAULT_OUTPUT = ROOT / "full_text/official_retry_assessments/assessment_20261009"
FIELDS = (
    "canonical_id", "doi", "title", "year", "primary_source", "sources",
    "publisher_platform", "assessment", "priority", "recommended_route",
    "evidence_statuses", "candidate_urls", "evidence_note",
)
OVERRIDES = {
    "ref_b8f1cc44ffe2799ed0f9a54c": (
        "replacement_required_wrong_pdf", "1",
        "review_official_issue_page_for_correct_article_pdf",
        "The previously downloaded official OA URL serves a different article.",
    ),
    "ref_cdad015becf64f3f2609c1cd": (
        "replacement_required_supplement_only", "1",
        "retrieve_main_article_from_official_aps_journal_page",
        "The available official file is supplementary material, not the article.",
    ),
    "ref_f9193b5e2f629390d182b6f5": (
        "metadata_conflict_wrong_zenodo_record", "4",
        "do_not_use_zenodo_record_search_title_and_authors",
        "DOI 10.5281/zenodo.200121 resolves to an unrelated entomology figure.",
    ),
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def classify(statuses: set[str], sources: set[str], has_license: bool,
             has_doi: bool) -> tuple[str, str, str, str]:
    if "oa_location_not_retrieved" in statuses or has_license:
        return (
            "open_official_or_repository_retry", "1",
            "retry_reviewed_open_access_url_in_browser",
            "A prior authoritative source reported an open-access location or license.",
        )
    if "network_error" in statuses and any("institutional" in item for item in sources):
        return (
            "institutional_transient_retry", "1",
            "retry_authenticated_institutional_route_once",
            "The authorized institutional route failed because of a transient network error.",
        )
    if statuses & {"access_denied", "authentication_required"}:
        return (
            "official_browser_or_institutional_retry", "2",
            "review_in_authorized_browser_or_library_resolver",
            "An official PDF route exists but rejected unattended access or requires authorization.",
        )
    if statuses & {"not_pdf", "manual_review", "browser_no_download", "download_failed", "http_error"}:
        return (
            "official_landing_manual_retry", "2",
            "inspect_official_landing_page_for_current_pdf_link",
            "The prior route reached an official page or obsolete PDF URL but did not return a valid PDF.",
        )
    if has_doi:
        return (
            "official_landing_no_pdf_identified", "3",
            "library_resolver_interlibrary_loan_or_author_request",
            "The DOI resolves to an official record, but no legal PDF route has been identified.",
        )
    return (
        "index_record_only_no_doi", "4",
        "identify_publisher_from_title_source_and_authors",
        "The bibliographic index record has no DOI or confirmed document route.",
    )


def run(missing: Path, retrieval_runs: Path, output: Path) -> dict[str, object]:
    with missing.open(encoding="utf-8", newline="") as handle:
        missing_rows = list(csv.DictReader(handle))
    missing_by_id = {row["canonical_id"]: row for row in missing_rows}
    if len(missing_rows) != len(missing_by_id):
        raise ValueError("Missing report contains duplicate canonical_id values")

    attempts: dict[str, list[dict[str, str]]] = defaultdict(list)
    logs = sorted(retrieval_runs.glob("*/pdf_retrieval_log.csv"))
    for log in logs:
        with log.open(encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                if row.get("canonical_id") in missing_by_id:
                    attempts[row["canonical_id"]].append(row)

    rows = []
    for canonical_id, source in missing_by_id.items():
        history = attempts[canonical_id]
        statuses = {row.get("status", "") for row in history if row.get("status")}
        evidence_sources = {row.get("source", "") for row in history if row.get("source")}
        urls = sorted({
            row.get("candidate_url", "") for row in history if row.get("candidate_url")
        })
        decision = OVERRIDES.get(canonical_id) or classify(
            statuses, evidence_sources,
            any(row.get("license") for row in history), bool(source.get("doi")),
        )
        assessment, priority, route, note = decision
        rows.append({
            **{field: source.get(field, "") for field in FIELDS},
            "assessment": assessment, "priority": priority,
            "recommended_route": route,
            "evidence_statuses": "; ".join(sorted(statuses)),
            "candidate_urls": "; ".join(urls), "evidence_note": note,
        })
    rows.sort(key=lambda row: (row["priority"], row["assessment"], row["canonical_id"]))

    output.mkdir(parents=True, exist_ok=False)
    detail = output / "official_retry_assessment.csv"
    with detail.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    counts = Counter(row["assessment"] for row in rows)
    retryable = sum(row["priority"] in {"1", "2"} for row in rows)
    summary = {
        "run_id": output.name,
        "completed_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "missing_records_assessed": len(rows),
        "priority_1_or_2_official_retries": retryable,
        "assessment_counts": dict(sorted(counts.items())),
        "missing_report_sha256": sha256(missing),
        "retrieval_logs_reviewed": len(logs),
        "assessment_sha256": sha256(detail),
        "limitation": (
            "Priority indicates evidence for another authorized attempt, not guaranteed PDF access. "
            "Every downloaded candidate still requires bibliographic validation."
        ),
    }
    (output / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--missing", type=Path, default=DEFAULT_MISSING)
    parser.add_argument("--retrieval-runs", type=Path, default=ROOT / "full_text/retrieval_runs")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    rooted = lambda path: path if path.is_absolute() else ROOT / path
    print(json.dumps(run(rooted(args.missing), rooted(args.retrieval_runs),
                         rooted(args.output_dir)), ensure_ascii=False))


if __name__ == "__main__":
    main()
