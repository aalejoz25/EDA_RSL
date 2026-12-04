"""Export missing full-text references grouped by source database and publisher."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parent
DEFAULT_LEDGER = ROOT / "full_text/ledger_runs/consolidate_20261001_after_springer_all/full_text_ledger.csv"
DEFAULT_OUTPUT = ROOT / "full_text/missing_reports/missing_20261001_after_springer"
USABLE = {"verified", "probable_pending_human_review"}
PUBLISHERS = {
    "10.1016": "Elsevier / ScienceDirect",
    "10.1109": "IEEE Xplore",
    "10.1007": "Springer Nature",
    "10.11975": "Transactions of the Chinese Society of Agricultural Engineering",
    "10.13031": "ASABE",
    "10.1111": "Wiley",
    "10.1002": "Wiley",
    "10.17660": "ISHS / Acta Horticulturae",
    "10.1080": "Taylor & Francis",
    "10.1117": "SPIE",
    "10.1155": "Hindawi / Wiley",
    "10.1177": "SAGE",
    "10.1364": "Optica Publishing Group",
    "10.1039": "Royal Society of Chemistry",
    "10.1063": "AIP Publishing",
    "10.1093": "Oxford University Press",
    "10.1201": "CRC Press / Taylor & Francis",
    "10.3389": "Frontiers",
}
FIELDS = (
    "canonical_id", "doi", "title", "year", "primary_source", "sources",
    "publisher_platform", "retrieval_state", "attempt_statuses", "candidate_url",
    "source_url", "manual_action",
)


def publisher_platform(doi: str) -> str:
    if not doi:
        return "No DOI"
    prefix = doi.split("/", 1)[0].casefold()
    return PUBLISHERS.get(prefix, f"Other publisher ({prefix})")


def run(ledger: Path, output: Path) -> dict[str, object]:
    with ledger.open(encoding="utf-8", newline="") as handle:
        missing = [row for row in csv.DictReader(handle) if row["retrieval_state"] not in USABLE]
    rows = []
    for row in missing:
        item = {field: row.get(field, "") for field in FIELDS}
        item["publisher_platform"] = publisher_platform(row["doi"])
        rows.append(item)
    rows.sort(key=lambda row: (row["primary_source"], row["publisher_platform"], row["canonical_id"]))
    output.mkdir(parents=True, exist_ok=False)
    detail = output / "missing_references_by_database.csv"
    with detail.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    summary = {
        "missing_without_usable_pdf": len(rows),
        "by_primary_source": dict(sorted(Counter(row["primary_source"] for row in rows).items())),
        "by_source_combination": dict(sorted(Counter(row["sources"] for row in rows).items())),
        "by_publisher_platform": dict(Counter(row["publisher_platform"] for row in rows).most_common()),
        "by_retrieval_state": dict(sorted(Counter(row["retrieval_state"] for row in rows).items())),
    }
    (output / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", type=Path, default=DEFAULT_LEDGER)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    print(json.dumps(run(args.ledger, args.output_dir), ensure_ascii=False))


if __name__ == "__main__":
    main()
