"""Prepare a reconciled RIS package for title-and-abstract screening in Elicit."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parent
DEFAULT_CORPUS = ROOT / "enrichment_runs/enrich_20260916_v22_candidate_sjr2025/enriched_records.csv"
DEFAULT_LEDGER = (
    ROOT / "full_text/ledger_runs/consolidate_20261009_after_official_plan/full_text_ledger.csv"
)
FIELDS = (
    "canonical_id", "doi", "title", "year", "authors", "abstract",
    "source_title", "document_type", "primary_source", "sources",
    "retrieval_state", "best_validation_status", "best_file_path", "best_sha256",
    "screening_basis", "elicit_upload_status", "elicit_record_id",
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def clean_ris(value: str) -> str:
    return " ".join((value or "").replace("\r", " ").replace("\n", " ").split())


def ris_record(row: dict[str, str]) -> str:
    document_type = row.get("document_type", "").casefold()
    kind = "CPAPER" if "conference" in document_type else "CHAP" if "chapter" in document_type else "JOUR"
    lines = [f"TY  - {kind}", f"ID  - {row['canonical_id']}", f"TI  - {clean_ris(row['title'])}"]
    for author in (part.strip() for part in row.get("authors", "").split(";") if part.strip()):
        lines.append(f"AU  - {clean_ris(author)}")
    lines.append(f"AB  - {clean_ris(row['abstract'])}")
    if row.get("year"):
        lines.append(f"PY  - {row['year']}")
    if row.get("source_title"):
        lines.append(f"JO  - {clean_ris(row['source_title'])}")
    if row.get("doi"):
        lines.extend([f"DO  - {row['doi']}", f"UR  - https://doi.org/{row['doi']}"])
    lines.extend([f"N1  - canonical_id: {row['canonical_id']}", "ER  - ", ""])
    return "\n".join(lines)


def run(corpus: Path, ledger: Path, output: Path) -> dict[str, object]:
    with corpus.open(encoding="utf-8", newline="") as handle:
        records = list(csv.DictReader(handle))
    with ledger.open(encoding="utf-8", newline="") as handle:
        states = {row["canonical_id"]: row for row in csv.DictReader(handle)}
    if len(records) != len({row["canonical_id"] for row in records}):
        raise ValueError("Corpus contains duplicate canonical_id values")
    if {row["canonical_id"] for row in records} != set(states):
        raise ValueError("Corpus and full-text ledger canonical_id sets differ")
    if any(not row.get("title") or not row.get("abstract") for row in records):
        raise ValueError("Every Elicit metadata record must contain title and abstract")
    output.mkdir(parents=True, exist_ok=False)
    queue = []
    ris = []
    for record in records:
        state = states[record["canonical_id"]]
        queue.append({
            **{field: record.get(field, "") for field in FIELDS},
            "retrieval_state": state["retrieval_state"],
            "best_validation_status": state["best_validation_status"],
            "best_file_path": state["best_file_path"],
            "best_sha256": state["best_sha256"],
            "screening_basis": "title_abstract",
            "elicit_upload_status": "pending",
            "elicit_record_id": "",
        })
        ris.append(ris_record(record))
    queue.sort(key=lambda row: row["canonical_id"])
    queue_path = output / "elicit_metadata_screening_queue.csv"
    with queue_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, FIELDS)
        writer.writeheader()
        writer.writerows(queue)
    ris_path = output / "elicit_title_abstract_import.ris"
    ris_path.write_text("\n".join(ris), encoding="utf-8")
    counts = Counter(row["retrieval_state"] for row in queue)
    manifest = {
        "run_id": output.name,
        "completed_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "records": len(queue),
        "records_with_title": sum(bool(row["title"]) for row in queue),
        "records_with_abstract": sum(bool(row["abstract"]) for row in queue),
        "retrieval_state_counts": dict(sorted(counts.items())),
        "corpus_sha256": sha256(corpus), "ledger_sha256": sha256(ledger),
        "queue_sha256": sha256(queue_path), "ris_sha256": sha256(ris_path),
        "screening_scope": "All unique records; title/abstract screening only.",
        "limitation": "Metadata screening cannot establish full-text eligibility or support data extraction.",
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=DEFAULT_CORPUS)
    parser.add_argument("--ledger", type=Path, default=DEFAULT_LEDGER)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    rooted = lambda path: path if path.is_absolute() else ROOT / path
    print(json.dumps(run(rooted(args.corpus), rooted(args.ledger), rooted(args.output_dir)),
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
