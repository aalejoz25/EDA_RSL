"""Collect one verified PDF per corpus reference into a delivery directory."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parent
DEFAULT_LEDGER = ROOT / "full_text/ledger_runs/consolidate_20261001_after_springer_all/full_text_ledger.csv"
DEFAULT_OUTPUT = ROOT / "full_text/verified_corpus_20261001"
FIELDS = (
    "canonical_id", "doi", "title", "validation_status", "source_file_path",
    "delivery_file_path", "sha256",
)


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def run(ledger: Path, output: Path, include_probable: bool = False) -> dict[str, object]:
    states = {"verified"}
    if include_probable:
        states.add("probable_pending_human_review")
    with ledger.open(encoding="utf-8", newline="") as handle:
        rows = [row for row in csv.DictReader(handle) if row["retrieval_state"] in states]
    if len(rows) != len({row["canonical_id"] for row in rows}):
        raise ValueError("Verified ledger rows must have unique canonical_id values")
    output.mkdir(parents=True, exist_ok=False)
    pdfs = output / "pdfs"
    pdfs.mkdir()
    manifest_rows = []
    hardlinks = 0
    for row in rows:
        source = ROOT / row["best_file_path"]
        if not source.is_file() or file_sha256(source) != row["best_sha256"]:
            raise ValueError(f"Missing or changed verified source: {source}")
        target = pdfs / f"{row['canonical_id']}.pdf"
        try:
            os.link(source, target)
            hardlinks += 1
        except OSError:
            shutil.copy2(source, target)
        manifest_rows.append({
            "canonical_id": row["canonical_id"], "doi": row["doi"], "title": row["title"],
            "validation_status": row["retrieval_state"],
            "source_file_path": row["best_file_path"],
            "delivery_file_path": str(target.relative_to(ROOT)), "sha256": row["best_sha256"],
        })
    manifest = output / ("available_pdf_manifest.csv" if include_probable else "verified_pdf_manifest.csv")
    with manifest.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, FIELDS)
        writer.writeheader()
        writer.writerows(manifest_rows)
    summary = {
        "verified_references": sum(row["retrieval_state"] == "verified" for row in rows),
        "probable_references": sum(row["retrieval_state"] == "probable_pending_human_review" for row in rows),
        "pdf_files": len(list(pdfs.glob("*.pdf"))),
        "hardlinks": hardlinks, "copies": len(rows) - hardlinks,
        "ledger": str(ledger.relative_to(ROOT)), "manifest_sha256": file_sha256(manifest),
    }
    (output / "manifest.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", type=Path, default=DEFAULT_LEDGER)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--include-probable", action="store_true")
    args = parser.parse_args()
    rooted = lambda path: path if path.is_absolute() else ROOT / path
    print(json.dumps(run(rooted(args.ledger), rooted(args.output_dir), args.include_probable), ensure_ascii=False))


if __name__ == "__main__":
    main()
