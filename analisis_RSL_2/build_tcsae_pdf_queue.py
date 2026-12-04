"""Build official PDF candidates for Transactions of the CSAE DOI records."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from retrieve_openalex_full_text import FIELDS, ROOT


DEFAULT_CORPUS = ROOT / "enrichment_runs/enrich_20260916_v22_candidate_sjr2025/enriched_records.csv"
DEFAULT_LEDGER = ROOT / "full_text/ledger_runs/consolidate_20261001_after_resolved_no_doi/full_text_ledger.csv"
DEFAULT_OUTPUT = ROOT / "full_text/queue_runs/tcsae_20261001_all_missing"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(corpus: Path, ledger: Path, output: Path) -> dict[str, object]:
    with ledger.open(encoding="utf-8", newline="") as handle:
        missing = {
            row["canonical_id"] for row in csv.DictReader(handle)
            if row["retrieval_state"] not in {"verified", "probable_pending_human_review"}
        }
    with corpus.open(encoding="utf-8", newline="") as handle:
        source_rows = [row for row in csv.DictReader(handle)
                       if row["canonical_id"] in missing
                       and row.get("doi", "").casefold().startswith("10.11975/")]
    output.mkdir(parents=True, exist_ok=False)
    queue = output / "pdf_retrieval_log.csv"
    rows = []
    for row in source_rows:
        record = {field: "" for field in FIELDS}
        record.update(
            canonical_id=row["canonical_id"], doi=row["doi"], title=row["title"],
            source="tcsae_official_pattern",
            candidate_url=f"http://www.tcsae.org/cn/article/pdf/preview/{row['doi']}.pdf",
            version="publishedVersion", status="access_denied",
            attempted_at_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            notes="Official PDF pattern confirmed in the journal article interface; browser retrieval pending.",
        )
        rows.append(record)
    with queue.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    manifest = {
        "run_id": output.name, "completed_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "corpus_sha256": sha256(corpus), "ledger_sha256": sha256(ledger),
        "candidates": len(rows), "queue_sha256": sha256(queue),
        "method": "Official journal PDF URL pattern observed in the public article interface",
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=DEFAULT_CORPUS)
    parser.add_argument("--ledger", type=Path, default=DEFAULT_LEDGER)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    print(json.dumps(run(args.corpus, args.ledger, args.output_dir), ensure_ascii=False))


if __name__ == "__main__":
    main()
