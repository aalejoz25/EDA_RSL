"""Orchestrate auditable full-text retrieval from legal open and authorized sources."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parent
DEFAULT_LEDGER = (
    ROOT / "full_text/ledger_runs/consolidate_20261009_after_official_plan"
    / "full_text_ledger.csv"
)
DEFAULT_RUN_ID = "legal_20261009_refresh"
DEFAULT_STAGES = (
    "openalex", "europe_pmc", "semantic_scholar", "openaire",
    "open_databases", "figshare", "arxiv", "cgspace",
    "internet_archive", "lareferencia", "unpaywall", "core",
)


@dataclass(frozen=True)
class Stage:
    name: str
    script: str
    arguments: tuple[str, ...]
    required_environment: str = ""


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stage_catalog(timeout: float, workers: int) -> dict[str, Stage]:
    common_workers = ("--workers", str(workers), "--timeout", str(timeout))
    return {
        "openalex": Stage("openalex", "retrieve_openalex_missing_by_doi.py", common_workers),
        "europe_pmc": Stage("europe_pmc", "retrieve_europe_pmc_full_text.py", common_workers),
        "semantic_scholar": Stage(
            "semantic_scholar", "retrieve_semantic_scholar_full_text.py", common_workers
        ),
        "openaire": Stage(
            "openaire", "retrieve_openaire_full_text.py",
            ("--timeout", str(max(timeout, 120)), "--batch-size", "25", "--delay", "2"),
        ),
        "open_databases": Stage(
            "open_databases", "retrieve_open_databases_full_text.py",
            ("--timeout", str(timeout), "--delay", "0.2"),
        ),
        "figshare": Stage(
            "figshare", "retrieve_figshare_full_text.py",
            ("--timeout", str(timeout), "--delay", "1.1"),
        ),
        "arxiv": Stage(
            "arxiv", "retrieve_arxiv_full_text.py",
            ("--timeout", str(timeout), "--delay", "3.1"),
        ),
        "cgspace": Stage(
            "cgspace", "retrieve_cgspace_full_text.py",
            ("--timeout", str(timeout), "--delay", "1"),
        ),
        "internet_archive": Stage(
            "internet_archive", "retrieve_internet_archive_full_text.py",
            ("--timeout", str(timeout), "--delay", "1"),
        ),
        "lareferencia": Stage(
            "lareferencia", "retrieve_lareferencia_full_text.py",
            ("--timeout", str(timeout), "--delay", "0.5"),
        ),
        "unpaywall": Stage(
            "unpaywall", "retrieve_unpaywall_full_text.py",
            ("--timeout", str(timeout), "--delay", "0.25"), "UNPAYWALL_EMAIL",
        ),
        "core": Stage(
            "core", "retrieve_core_full_text.py",
            ("--timeout", str(timeout), "--delay", "2.1"), "CORE_API_KEY",
        ),
    }


def selected_stages(names: str, timeout: float, workers: int) -> list[Stage]:
    catalog = stage_catalog(timeout, workers)
    requested = [name.strip() for name in names.split(",") if name.strip()]
    unknown = sorted(set(requested) - catalog.keys())
    if unknown:
        raise ValueError(f"Unknown legal retrieval stage: {unknown[0]}")
    if len(requested) != len(set(requested)):
        raise ValueError("Legal retrieval stages must be unique")
    return [catalog[name] for name in requested]


def run(ledger: Path, run_id: str, stages: list[Stage], stage_timeout: float,
        dry_run: bool = False) -> dict[str, object]:
    if not ledger.is_file():
        raise FileNotFoundError(ledger)
    orchestration = ROOT / "full_text/orchestration_runs" / run_id
    orchestration.mkdir(parents=True, exist_ok=False)
    results = []
    for stage in stages:
        output = ROOT / "full_text/retrieval_runs" / f"retrieve_{run_id}_{stage.name}"
        command = (
            sys.executable, str(ROOT / stage.script), "--ledger", str(ledger),
            "--output-dir", str(output), *stage.arguments,
        )
        result = {
            "stage": stage.name,
            "script": stage.script,
            "output_dir": str(output.relative_to(ROOT)),
            "required_environment": stage.required_environment,
        }
        if stage.required_environment and not os.environ.get(stage.required_environment, "").strip():
            result.update(status="skipped_missing_environment", returncode=None)
            results.append(result)
            continue
        if dry_run:
            result.update(status="planned", returncode=None)
            results.append(result)
            continue
        try:
            completed = subprocess.run(
                command, cwd=ROOT, capture_output=True, text=True,
                timeout=stage_timeout, check=False,
            )
            stdout = completed.stdout.strip().splitlines()
            stderr = completed.stderr.strip().splitlines()
            result.update(
                status="completed" if completed.returncode == 0 else "failed",
                returncode=completed.returncode,
                summary=stdout[-1][:1000] if stdout else "",
                error=stderr[-1][:1000] if stderr else "",
            )
        except subprocess.TimeoutExpired:
            result.update(status="timed_out", returncode=None)
        results.append(result)

    counts: dict[str, int] = {}
    for result in results:
        counts[result["status"]] = counts.get(result["status"], 0) + 1
    manifest = {
        "run_id": run_id,
        "completed_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "ledger": str(ledger.relative_to(ROOT)) if ledger.is_relative_to(ROOT) else str(ledger),
        "ledger_sha256": sha256(ledger),
        "stage_timeout_seconds": stage_timeout,
        "dry_run": dry_run,
        "status_counts": dict(sorted(counts.items())),
        "stages": results,
        "policy": (
            "Only legal open-access, repository, bibliographic API, or explicitly authorized "
            "routes are used; authentication, CAPTCHA, paywalls, and access controls are not bypassed."
        ),
    }
    (orchestration / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({"run_id": run_id, "status_counts": manifest["status_counts"]},
                     ensure_ascii=False))
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", type=Path, default=DEFAULT_LEDGER)
    parser.add_argument("--run-id", default=DEFAULT_RUN_ID)
    parser.add_argument("--stages", default=",".join(DEFAULT_STAGES))
    parser.add_argument("--timeout", type=float, default=40)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--stage-timeout", type=float, default=1200)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if args.timeout <= 0 or args.stage_timeout <= 0 or not 1 <= args.workers <= 4:
        parser.error("timeouts must be positive and workers must be between 1 and 4")
    ledger = args.ledger if args.ledger.is_absolute() else ROOT / args.ledger
    try:
        stages = selected_stages(args.stages, args.timeout, args.workers)
    except ValueError as error:
        parser.error(str(error))
    run(ledger, args.run_id, stages, args.stage_timeout, args.dry_run)


if __name__ == "__main__":
    main()
