"""Download one annual SCImago ranking and match journals locally by ISSN."""

from __future__ import annotations

import argparse
import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from enrich_references import normalized_header, sha256_file, split_issns


BASE_URL = "https://www.scimagojr.com/"
CITATION = "SCImago, (n.d.). SJR-SCImago Journal & Country Rank [Portal]. https://www.scimagojr.com"
OUTPUT_COLUMNS = [
    "Title",
    "Issn",
    "SJR",
    "SJR Best Quartile",
    "H index",
    "Year",
    "OpenAlex Source ID",
    "Matched ISSN",
    "Retrieved At",
]
LOG_COLUMNS = [
    "source_id",
    "source_title",
    "lookup_issns",
    "matched_issn",
    "status",
    "retrieved_at",
    "message",
]


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def source_lookups(frame: pd.DataFrame) -> list[dict[str, str]]:
    required = {"openalex_source_id", "display_name", "issn_l", "issns"}
    missing = sorted(required - set(frame.columns))
    if missing:
        raise ValueError(f"Faltan columnas en journal_metrics.csv: {', '.join(missing)}")
    return [
        {
            "source_id": row["openalex_source_id"],
            "source_title": row["display_name"],
            "lookup_issns": "; ".join(split_issns(row["issn_l"], row["issns"])),
        }
        for _, row in frame.iterrows()
    ]


def read_ranking(path: Path) -> pd.DataFrame:
    frame = pd.read_csv(path, sep=";", engine="c", dtype=str, keep_default_na=False)
    headers = {normalized_header(column): column for column in frame.columns}
    required = {"title", "issn", "sjr", "sjrbestquartile"}
    missing = sorted(required - set(headers))
    if missing:
        raise ValueError(f"El ranking anual no contiene columnas requeridas: {', '.join(missing)}")
    rename = {
        headers["title"]: "Title",
        headers["issn"]: "Issn",
        headers["sjr"]: "SJR",
        headers["sjrbestquartile"]: "SJR Best Quartile",
    }
    if "hindex" in headers:
        rename[headers["hindex"]] = "H index"
    frame = frame.rename(columns=rename)
    if "H index" not in frame:
        frame["H index"] = ""
    frame["SJR"] = frame["SJR"].str.replace(",", ".", regex=False)
    return frame


def match_ranking(
    journal_metrics: pd.DataFrame,
    ranking: pd.DataFrame,
    *,
    year: int,
    retrieved_at: str,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    by_issn: dict[str, pd.Series] = {}
    for _, row in ranking.iterrows():
        for issn in split_issns(row["Issn"]):
            by_issn.setdefault(issn, row)

    results: list[dict[str, str]] = []
    logs: list[dict[str, str]] = []
    for source in source_lookups(journal_metrics):
        lookup_issns = split_issns(source["lookup_issns"])
        matched_issn = next((issn for issn in lookup_issns if issn in by_issn), "")
        if matched_issn:
            match = by_issn[matched_issn]
            results.append(
                {
                    "Title": match["Title"],
                    "Issn": match["Issn"],
                    "SJR": match["SJR"],
                    "SJR Best Quartile": match["SJR Best Quartile"],
                    "H index": match["H index"],
                    "Year": str(year),
                    "OpenAlex Source ID": source["source_id"],
                    "Matched ISSN": matched_issn,
                    "Retrieved At": retrieved_at,
                }
            )
            status = "matched_issn"
            message = ""
        elif lookup_issns:
            status = "not_found"
            message = "Ningun ISSN de OpenAlex aparece en el ranking anual"
        else:
            status = "missing_issn"
            message = "La fuente OpenAlex no tiene ISSN"
        logs.append(
            {
                **source,
                "matched_issn": matched_issn,
                "status": status,
                "retrieved_at": retrieved_at,
                "message": message,
            }
        )
    return pd.DataFrame(results, columns=OUTPUT_COLUMNS), pd.DataFrame(logs, columns=LOG_COLUMNS)


def download_annual_ranking(destination: Path, year: int, *, headless: bool) -> str:
    from playwright.sync_api import Error, TimeoutError as PlaywrightTimeoutError, sync_playwright

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=headless)
        context = browser.new_context(accept_downloads=True, locale="en-US")
        page = context.new_page()
        page.goto(f"{BASE_URL}journalrank.php?year={year}", wait_until="domcontentloaded", timeout=60_000)
        if page.title() == "Just a moment...":
            try:
                page.wait_for_function("document.title !== 'Just a moment...'", timeout=60_000)
            except PlaywrightTimeoutError as exc:
                raise RuntimeError(
                    "SCImago no autorizo la descarga automatizada. Descargue una vez el ranking anual "
                    "en su navegador y repita con --raw-csv; no se intentara evadir la comprobacion."
                ) from exc
        if "Scientific Journal Rankings" not in page.title():
            raise RuntimeError(f"SCImago no presento el ranking anual: {page.title()}")

        with page.expect_download(timeout=60_000) as download_info:
            try:
                page.goto(f"{BASE_URL}journalrank.php?out=xls", wait_until="commit", timeout=60_000)
            except Error as exc:
                if "Download is starting" not in str(exc):
                    raise
        download = download_info.value
        download.save_as(destination)
        suggested_name = download.suggested_filename
        context.close()
        browser.close()

    suggested_year = re.search(r"\b(20\d{2})\b", suggested_name)
    if suggested_year and int(suggested_year.group(1)) != year:
        destination.unlink(missing_ok=True)
        raise ValueError(f"SCImago entrego {suggested_name}, no el ranking solicitado de {year}")
    return suggested_name


def collect(
    input_path: Path,
    output_dir: Path,
    *,
    year: int,
    raw_csv: Path | None,
    headless: bool,
) -> dict[str, Any]:
    if output_dir.exists():
        raise FileExistsError(f"El directorio de salida ya existe: {output_dir}")
    journal_metrics = pd.read_csv(input_path, dtype=str, keep_default_na=False)
    output_dir.mkdir(parents=True)
    started_at = utc_now()
    raw_path = output_dir / f"scimagojr_{year}_raw.csv"
    if raw_csv:
        shutil.copyfile(raw_csv, raw_path)
        acquisition = "provided_annual_csv"
        suggested_name = raw_csv.name
    else:
        suggested_name = download_annual_ranking(raw_path, year, headless=headless)
        acquisition = "single_browser_download"

    retrieved_at = utc_now()
    ranking = read_ranking(raw_path)
    metrics, ledger = match_ranking(journal_metrics, ranking, year=year, retrieved_at=retrieved_at)
    metrics_path = output_dir / f"scimago_{year}.csv"
    ledger_path = output_dir / "scimago_match_log.csv"
    metrics.to_csv(metrics_path, index=False)
    ledger.to_csv(ledger_path, index=False)

    manifest = {
        "started_at": started_at,
        "completed_at": utc_now(),
        "input_path": str(input_path),
        "input_sha256": sha256_file(input_path),
        "year": year,
        "sources": len(journal_metrics),
        "sources_with_issn": int(ledger["status"].ne("missing_issn").sum()),
        "sources_matched": len(metrics),
        "ranking_rows": len(ranking),
        "acquisition": acquisition,
        "download_name": suggested_name,
        "source": BASE_URL,
        "citation": CITATION,
        "usage": "non-commercial research",
        "outputs": {},
    }
    for path, rows in [(raw_path, len(ranking)), (metrics_path, len(metrics)), (ledger_path, len(ledger))]:
        manifest["outputs"][path.name] = {"rows": rows, "sha256": sha256_file(path)}
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="journal_metrics.csv generado por OpenAlex")
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--year", type=int, required=True)
    parser.add_argument("--raw-csv", type=Path, help="Ranking anual ya descargado; evita abrir el navegador")
    parser.add_argument("--headed", action="store_true", help="Muestra Chromium durante la descarga unica")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    manifest = collect(
        args.input,
        args.output_dir,
        year=args.year,
        raw_csv=args.raw_csv,
        headless=not args.headed,
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
