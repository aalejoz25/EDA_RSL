"""Validate local PDF candidates against the canonical bibliographic corpus."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
import subprocess
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parent
DEFAULT_AUDIT = (
    ROOT / "full_text" / "audit_runs" / "audit_20260922_v22_dry_run"
    / "full_text_availability_audit.csv"
)
DEFAULT_RUNS = ROOT / "full_text" / "retrieval_runs"
DEFAULT_OUTPUT = (
    ROOT / "full_text" / "validation_runs" / "validate_20260930_local_pdfs"
)
FIELDS = (
    "canonical_id", "doi", "title", "year", "retrieval_run", "file_path",
    "size_bytes", "pages", "sha256", "pdf_signature", "pdf_eof",
    "extracted_chars_first_five_pages", "doi_match", "title_token_coverage",
    "year_match", "validation_status", "validation_basis", "validated_at_utc",
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def normalize(value: str) -> str:
    separated = re.sub(r"[^\w]+", " ", value.lower(), flags=re.UNICODE)
    ascii_value = unicodedata.normalize("NFKD", separated).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", ascii_value).strip()


def title_coverage(title: str, text: str) -> float:
    title_tokens = {token for token in normalize(title).split() if len(token) > 2}
    if not title_tokens:
        return 0.0
    return len(title_tokens & set(normalize(text).split())) / len(title_tokens)


def classify(*, structurally_valid: bool, pages: int, text_chars: int,
             doi_expected: bool, doi_match: bool, coverage: float,
             year_match: bool) -> tuple[str, str]:
    if not structurally_valid or pages < 1:
        return "invalid", "The file is not a readable PDF with at least one page."
    if text_chars < 500:
        return "manual_review", "PDF is readable but has insufficient extractable text; it may be scanned."
    if doi_expected and doi_match and coverage >= 0.75:
        return "verified", "Expected DOI and at least 75% of significant title tokens match."
    if doi_expected and doi_match and year_match:
        return "probable", "Expected DOI and publication year match; title confirmation requires human review."
    if coverage >= 0.90:
        return "probable", "At least 90% of significant title tokens match; DOI confirmation is absent."
    return "manual_review", "Automatic DOI/title evidence is insufficient for acceptance."


def pdf_pages(path: Path) -> int:
    result = subprocess.run(
        ["pdfinfo", str(path)], capture_output=True, text=True, timeout=30,
        check=False,
    )
    match = re.search(r"^Pages:\s+(\d+)", result.stdout, re.MULTILINE)
    return int(match.group(1)) if result.returncode == 0 and match else 0


def first_pages_text(path: Path, pages: int) -> str:
    result = subprocess.run(
        ["pdftotext", "-f", "1", "-l", str(min(5, max(1, pages))), str(path), "-"],
        capture_output=True, text=True, errors="replace", timeout=60, check=False,
    )
    return result.stdout if result.returncode == 0 else ""


def validate(path: Path, metadata: dict[str, str]) -> dict[str, str]:
    data_start = path.read_bytes()[:1024]
    with path.open("rb") as stream:
        stream.seek(max(0, path.stat().st_size - 2048))
        data_end = stream.read()
    signature = data_start.lstrip().startswith(b"%PDF-")
    eof = b"%%EOF" in data_end
    pages = pdf_pages(path) if signature else 0
    text = first_pages_text(path, pages) if pages else ""
    normalized_text = normalize(text)
    expected_doi = normalize(metadata["doi"]).replace(" ", "")
    doi_match = bool(expected_doi and expected_doi in normalized_text.replace(" ", ""))
    coverage = title_coverage(metadata["title"], text)
    year_match = bool(metadata["year"] and metadata["year"] in text)
    status, basis = classify(
        structurally_valid=signature and eof, pages=pages,
        text_chars=len(normalized_text), doi_expected=bool(expected_doi),
        doi_match=doi_match, coverage=coverage, year_match=year_match,
    )
    return {
        "canonical_id": metadata["canonical_id"], "doi": metadata["doi"],
        "title": metadata["title"], "year": metadata["year"],
        "retrieval_run": path.parent.parent.name,
        "file_path": str(path.relative_to(ROOT)), "size_bytes": str(path.stat().st_size),
        "pages": str(pages), "sha256": sha256(path),
        "pdf_signature": str(signature).lower(), "pdf_eof": str(eof).lower(),
        "extracted_chars_first_five_pages": str(len(normalized_text)),
        "doi_match": str(doi_match).lower(), "title_token_coverage": f"{coverage:.4f}",
        "year_match": str(year_match).lower(), "validation_status": status,
        "validation_basis": basis,
        "validated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def run(audit: Path, retrieval_runs: Path, output: Path) -> dict[str, object]:
    for command in ("pdfinfo", "pdftotext"):
        if not shutil.which(command):
            raise RuntimeError(f"Required command not found: {command}")
    with audit.open(encoding="utf-8", newline="") as handle:
        metadata = {row["canonical_id"]: row for row in csv.DictReader(handle)}
    pdfs = sorted(retrieval_runs.glob("*/pdfs/*.pdf"))
    if not pdfs:
        raise ValueError("No local PDF candidates found")
    ids = [path.stem for path in pdfs]
    missing = sorted(set(ids) - metadata.keys())
    if missing:
        raise ValueError(f"PDF canonical_id absent from audit: {missing[0]}")

    output.mkdir(parents=True, exist_ok=False)
    rows = [validate(path, metadata[path.stem]) for path in pdfs]
    rows.sort(key=lambda row: row["canonical_id"])
    ledger = output / "full_text_validation.csv"
    with ledger.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    counts = Counter(row["validation_status"] for row in rows)
    manifest = {
        "run_id": output.name,
        "completed_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "audit_path": str(audit.relative_to(ROOT)) if audit.is_relative_to(ROOT) else str(audit),
        "audit_sha256": sha256(audit),
        "files_evaluated": len(rows),
        "unique_canonical_ids": len(set(ids)),
        "status_counts": dict(sorted(counts.items())),
        "ledger_sha256": sha256(ledger),
        "method": "pdfinfo and pdftotext over the first five pages; exact DOI and title-token matching",
        "limitation": "Probable and manual-review files require human inspection; automated validation does not decide eligibility.",
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path, default=DEFAULT_AUDIT)
    parser.add_argument("--retrieval-runs", type=Path, default=DEFAULT_RUNS)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    manifest = run(args.audit, args.retrieval_runs, args.output_dir)
    print(json.dumps({"files_evaluated": manifest["files_evaluated"],
                      "status_counts": manifest["status_counts"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
