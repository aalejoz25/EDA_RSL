"""Audit DOI candidates for corpus records that have no DOI using Crossref metadata."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import time
import unicodedata
from datetime import datetime, timezone
from difflib import SequenceMatcher
from pathlib import Path

import requests

from retrieve_openalex_full_text import ROOT


DEFAULT_CORPUS = ROOT / "enrichment_runs/enrich_20260916_v22_candidate_sjr2025/enriched_records.csv"
DEFAULT_LEDGER = ROOT / "full_text/ledger_runs/consolidate_20261001_after_institutional_recheck_clean/full_text_ledger.csv"
DEFAULT_OUTPUT = ROOT / "full_text/identifier_runs/resolve_20261001_crossref_no_doi_v2"
FIELDS = (
    "canonical_id", "title", "year", "candidate_doi", "candidate_title",
    "candidate_year", "title_similarity", "year_match", "match_status",
    "publisher", "type", "landing_url", "resource_urls", "notes",
)


def normalize(value: str) -> str:
    value = unicodedata.normalize("NFKD", value or "").encode("ascii", "ignore").decode()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", value.casefold()).split())


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def candidate_year(item: dict) -> str:
    for key in ("published-print", "published-online", "issued", "created"):
        parts = item.get(key, {}).get("date-parts", [])
        if parts and parts[0]:
            return str(parts[0][0])
    return ""


def resolve(row: dict[str, str], mailto: str, timeout: float) -> dict[str, str]:
    user_agent = "EDA-RSL/1.0"
    if mailto:
        user_agent += f" (mailto:{mailto})"
    headers = {"User-Agent": user_agent}
    params = {"query.bibliographic": row["title"], "rows": 5, "select": "DOI,title,publisher,type,URL,link,published-print,published-online,issued,created"}
    result = {field: "" for field in FIELDS}
    result.update(canonical_id=row["canonical_id"], title=row["title"], year=row.get("year", ""))
    try:
        response = requests.get("https://api.crossref.org/works", params=params, headers=headers,
                                timeout=(8, timeout))
        response.raise_for_status()
        items = response.json()["message"]["items"]
    except (requests.RequestException, KeyError, ValueError) as error:
        result.update(match_status="lookup_error", notes=type(error).__name__)
        return result
    if not items:
        result["match_status"] = "no_candidate"
        return result
    expected = normalize(row["title"])
    item = max(items, key=lambda value: SequenceMatcher(
        None, expected, normalize(" ".join(value.get("title", [])))
    ).ratio())
    title = " ".join(item.get("title", []))
    similarity = SequenceMatcher(None, expected, normalize(title)).ratio()
    year = candidate_year(item)
    year_match = bool(row.get("year") and year and row["year"] == year)
    if similarity >= 0.97 and (year_match or not row.get("year") or not year):
        status = "strong_candidate"
    elif similarity >= 0.90:
        status = "probable_candidate"
    else:
        status = "weak_candidate"
    links = [link.get("URL", "") for link in item.get("link", []) if link.get("URL")]
    result.update(
        candidate_doi=item.get("DOI", "").casefold(), candidate_title=title,
        candidate_year=year, title_similarity=f"{similarity:.4f}",
        year_match=str(year_match).lower(), match_status=status,
        publisher=item.get("publisher", ""), type=item.get("type", ""),
        landing_url=item.get("URL", ""), resource_urls=" | ".join(links),
    )
    return result


def run(corpus: Path, ledger: Path, output: Path, mailto: str, timeout: float,
        delay: float) -> dict[str, object]:
    with ledger.open(encoding="utf-8", newline="") as handle:
        missing_ids = {
            row["canonical_id"] for row in csv.DictReader(handle)
            if row["retrieval_state"] not in {"verified", "probable_pending_human_review"}
        }
    with corpus.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        fieldnames = list(reader.fieldnames or [])
        rows = [row for row in reader
                if row["canonical_id"] in missing_ids and not row.get("doi")]
    output.mkdir(parents=True, exist_ok=False)
    results = []
    for row in rows:
        results.append(resolve(row, mailto, timeout))
        time.sleep(delay)
    audit = output / "doi_resolution_audit.csv"
    with audit.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, FIELDS)
        writer.writeheader()
        writer.writerows(results)
    strong = {row["canonical_id"]: row["candidate_doi"] for row in results
              if row["match_status"] == "strong_candidate"}
    queue = output / "strong_doi_candidates.csv"
    with queue.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames)
        writer.writeheader()
        writer.writerows({**row, "doi": strong[row["canonical_id"]]}
                         for row in rows if row["canonical_id"] in strong)
    counts = {status: sum(row["match_status"] == status for row in results)
              for status in sorted({row["match_status"] for row in results})}
    manifest = {
        "run_id": output.name, "completed_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "corpus_sha256": sha256(corpus), "ledger_sha256": sha256(ledger),
        "records_without_doi": len(rows), "status_counts": counts,
        "strong_candidates_queued": len(strong),
        "audit_sha256": sha256(audit), "queue_sha256": sha256(queue),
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
    parser.add_argument("--mailto", default=os.environ.get("CROSSREF_MAILTO", ""))
    parser.add_argument("--timeout", type=float, default=20)
    parser.add_argument("--delay", type=float, default=0.5)
    args = parser.parse_args()
    if args.timeout <= 0 or args.delay < 0:
        parser.error("timeout must be positive and delay cannot be negative")
    print(json.dumps(run(args.corpus, args.ledger, args.output_dir, args.mailto,
                         args.timeout, args.delay), ensure_ascii=False))


if __name__ == "__main__":
    main()
