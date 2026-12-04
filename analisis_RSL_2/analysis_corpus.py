"""Adapt the deterministic ingestion output for the analytical notebook."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd


UNIQUE_REQUIRED_COLUMNS = {
    "canonical_id",
    "title",
    "year",
    "authors",
    "source_title",
    "abstract",
    "document_type",
}

NOTEBOOK_COLUMN_MAP = {
    "canonical_id": "Key",
    "document_type": "Item Type",
    "year": "Publication Year",
    "authors": "Author",
    "title": "Title",
    "source_title": "Publication Title",
    "doi": "DOI",
    "url": "Url",
    "abstract": "Abstract Note",
    "publication_date": "Date",
    "publisher": "Publisher",
    "author_h_index_max": "Author H-Index Max",
    "author_h_index_median": "Author H-Index Median",
    "journal_h_index_openalex": "Journal H-Index OpenAlex",
    "journal_sjr": "Journal SJR",
    "journal_sjr_best_quartile": "Journal SJR Quartile",
    "journal_sjr_year": "Journal SJR Year",
}


def load_analysis_corpus(path: str | Path) -> tuple[pd.DataFrame, dict[str, object]]:
    """Load one ingestion run's unique records without losing provenance fields."""
    input_path = Path(path)
    if not input_path.is_file():
        raise FileNotFoundError(
            f"No existe el corpus analítico: {input_path}. "
            "Ejecute primero la ingesta definitiva de las cuatro fuentes."
        )

    frame = pd.read_csv(input_path, dtype=str, keep_default_na=False)
    missing = sorted(UNIQUE_REQUIRED_COLUMNS - set(frame.columns))
    if missing:
        raise ValueError(
            "El archivo no cumple el contrato de unique_records.csv; "
            f"faltan columnas: {', '.join(missing)}"
        )
    if frame.empty:
        raise ValueError("El corpus analítico está vacío")
    if frame["canonical_id"].eq("").any() or frame["canonical_id"].duplicated().any():
        raise ValueError("canonical_id debe ser único y no vacío")
    if frame["title"].str.strip().eq("").any():
        raise ValueError("Todos los registros deben conservar un título")

    adapted = frame.copy()
    for source, target in NOTEBOOK_COLUMN_MAP.items():
        adapted[target] = adapted[source] if source in adapted else ""

    adapted["Publication Year"] = pd.to_numeric(
        adapted["Publication Year"], errors="coerce"
    )
    adapted["Author"] = adapted["Author"].str.replace(
        r"\s+and\s+", "; ", regex=True
    )
    for column in ("Item Type", "Publication Title", "Abstract Note"):
        adapted[column] = adapted[column].fillna("")

    manifest = {
        "input_path": str(input_path),
        "input_sha256": hashlib.sha256(input_path.read_bytes()).hexdigest(),
        "records": len(adapted),
        "records_with_abstract": int(adapted["Abstract Note"].str.strip().ne("").sum()),
        "canonical_ids_unique": True,
    }
    if "enrichment_run_id" in adapted:
        run_ids = sorted(value for value in adapted["enrichment_run_id"].unique() if value)
        manifest["enrichment_run_ids"] = run_ids
        manifest["records_matched_openalex"] = int(
            adapted.get("openalex_work_id", pd.Series("", index=adapted.index))
            .str.strip()
            .ne("")
            .sum()
        )
        manifest["records_with_author_h_index"] = int(
            adapted.get("author_h_index_max", pd.Series("", index=adapted.index))
            .str.strip()
            .ne("")
            .sum()
        )
        manifest["records_with_sjr_quartile"] = int(
            adapted.get("journal_sjr_best_quartile", pd.Series("", index=adapted.index))
            .str.strip()
            .ne("")
            .sum()
        )
    return adapted, manifest


def select_included_records(
    frame: pd.DataFrame, path: str | Path
) -> tuple[pd.DataFrame, dict[str, object]]:
    """Select included studies through an explicit canonical-ID ledger."""
    ledger_path = Path(path)
    if not ledger_path.is_file():
        raise FileNotFoundError(f"No existe el ledger de estudios incluidos: {ledger_path}")

    ledger = pd.read_csv(ledger_path, dtype=str, keep_default_na=False)
    if "canonical_id" not in ledger:
        raise ValueError("El ledger de incluidos debe contener canonical_id")
    included_ids = ledger["canonical_id"]
    if included_ids.eq("").any() or included_ids.duplicated().any():
        raise ValueError("El ledger debe contener canonical_id únicos y no vacíos")

    corpus_ids = set(frame["canonical_id"])
    missing_ids = sorted(set(included_ids) - corpus_ids)
    if missing_ids:
        raise ValueError(
            "El ledger contiene canonical_id ausentes del corpus maestro: "
            + ", ".join(missing_ids[:10])
        )

    selected = frame[frame["canonical_id"].isin(included_ids)].copy()
    if selected.empty:
        raise ValueError("El ledger no selecciona ningún estudio incluido")
    manifest = {
        "included_ledger_path": str(ledger_path),
        "included_ledger_sha256": hashlib.sha256(ledger_path.read_bytes()).hexdigest(),
        "included_records": len(selected),
    }
    return selected, manifest
