"""Audit locally available full-text routes without network requests or downloads."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent
DEFAULT_INPUT = (
    ROOT
    / "enrichment_runs"
    / "enrich_20260916_v22_candidate_sjr2025"
    / "enriched_records.csv"
)
DEFAULT_CACHE = ROOT / "enrichment_cache" / "openalex"
DEFAULT_OUTPUT = ROOT / "full_text" / "audit_runs" / "audit_20260922_v22_dry_run"

OUTPUT_COLUMNS = (
    "canonical_id",
    "title",
    "year",
    "doi",
    "primary_source",
    "sources",
    "openalex_work_id",
    "openalex_is_oa",
    "openalex_oa_status",
    "audit_route",
    "candidate_url",
    "candidate_url_source",
    "candidate_url_kind",
    "candidate_license",
    "candidate_version",
    "export_pdf_url",
    "source_url",
    "network_validation_required",
    "audit_note",
)


def normalize_doi(value: Any) -> str:
    doi = str(value or "").strip().lower()
    for prefix in (
        "https://doi.org/",
        "http://doi.org/",
        "http://dx.doi.org/",
        "doi:",
    ):
        if doi.startswith(prefix):
            doi = doi[len(prefix) :]
            break
    return doi.rstrip(" .;,")


def normalize_openalex_id(value: Any) -> str:
    return str(value or "").strip().rsplit("/", 1)[-1].upper()


def clean_url(value: Any) -> str:
    url = str(value or "").strip()
    return "" if url in {"0", "nan", "None"} else url


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_openalex_works(cache_dir: Path) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]], int]:
    by_doi: dict[str, dict[str, Any]] = {}
    by_id: dict[str, dict[str, Any]] = {}
    scanned = 0
    for path in sorted(cache_dir.glob("*.json")):
        scanned += 1
        try:
            envelope = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        payload = envelope.get("payload") or {}
        work_id = normalize_openalex_id(payload.get("id"))
        if not work_id.startswith("W") or "authorships" not in payload:
            continue
        by_id[work_id] = payload
        doi = normalize_doi(payload.get("doi"))
        if doi:
            by_doi[doi] = payload
    return by_doi, by_id, scanned


def location_with_pdf(work: dict[str, Any]) -> dict[str, Any]:
    locations = [item or {} for item in work.get("locations") or []]
    candidates = [item for item in locations if clean_url(item.get("pdf_url"))]
    if not candidates:
        return {}
    return max(
        candidates,
        key=lambda item: (
            bool(item.get("is_oa")),
            bool(item.get("license")),
            bool(item.get("is_accepted")),
        ),
    )


def choose_route(record: dict[str, str], work: dict[str, Any]) -> dict[str, str]:
    export_pdf = clean_url(record.get("pdf_url"))
    source_url = clean_url(record.get("url"))
    doi = normalize_doi(record.get("doi"))
    best = work.get("best_oa_location") or {}
    best_pdf = clean_url(best.get("pdf_url"))
    other = location_with_pdf(work)
    other_pdf = clean_url(other.get("pdf_url"))
    best_landing = clean_url(best.get("landing_page_url"))
    is_oa = (work.get("open_access") or {}).get("is_oa") is True

    if best_pdf:
        return {
            "audit_route": "openalex_best_pdf",
            "candidate_url": best_pdf,
            "candidate_url_source": "openalex_best_oa_location",
            "candidate_url_kind": "direct_pdf_candidate",
            "candidate_license": str(best.get("license") or ""),
            "candidate_version": str(best.get("version") or ""),
            "audit_note": "OpenAlex reports a PDF URL; content and access remain unvalidated.",
        }
    if other_pdf:
        return {
            "audit_route": "openalex_location_pdf",
            "candidate_url": other_pdf,
            "candidate_url_source": "openalex_alternate_location",
            "candidate_url_kind": "direct_pdf_candidate",
            "candidate_license": str(other.get("license") or ""),
            "candidate_version": str(other.get("version") or ""),
            "audit_note": "An alternate OpenAlex location reports a PDF URL; content and access remain unvalidated.",
        }
    if export_pdf:
        return {
            "audit_route": "export_pdf_url",
            "candidate_url": export_pdf,
            "candidate_url_source": "bibliographic_export",
            "candidate_url_kind": "platform_pdf_link_candidate",
            "candidate_license": "",
            "candidate_version": "",
            "audit_note": "The export contains a PDF link, which may require authorized platform access.",
        }
    if is_oa and best_landing:
        return {
            "audit_route": "openalex_oa_landing",
            "candidate_url": best_landing,
            "candidate_url_source": "openalex_best_oa_location",
            "candidate_url_kind": "open_access_landing_candidate",
            "candidate_license": str(best.get("license") or ""),
            "candidate_version": str(best.get("version") or ""),
            "audit_note": "OpenAlex reports open access but no direct PDF URL in the cached response.",
        }
    if doi:
        return {
            "audit_route": "doi_landing_only",
            "candidate_url": f"https://doi.org/{doi}",
            "candidate_url_source": "doi_resolver",
            "candidate_url_kind": "publisher_landing_candidate",
            "candidate_license": "",
            "candidate_version": "",
            "audit_note": "Only a DOI resolver is locally available; access status requires a network check.",
        }
    if source_url:
        return {
            "audit_route": "source_landing_only",
            "candidate_url": source_url,
            "candidate_url_source": "bibliographic_export",
            "candidate_url_kind": "source_landing_candidate",
            "candidate_license": "",
            "candidate_version": "",
            "audit_note": "Only a source landing page is locally available.",
        }
    return {
        "audit_route": "no_document_route",
        "candidate_url": "",
        "candidate_url_source": "",
        "candidate_url_kind": "none",
        "candidate_license": "",
        "candidate_version": "",
        "audit_note": "No DOI, PDF URL, or usable landing page is present in the local corpus.",
    }


def audit_records(input_path: Path, cache_dir: Path) -> tuple[list[dict[str, str]], dict[str, Any]]:
    with input_path.open(encoding="utf-8", newline="") as handle:
        records = list(csv.DictReader(handle))
    if not records:
        raise ValueError("El corpus enriquecido está vacío")
    required = {"canonical_id", "title", "doi", "url", "pdf_url", "openalex_work_id"}
    missing = sorted(required - set(records[0]))
    if missing:
        raise ValueError(f"Faltan columnas requeridas: {', '.join(missing)}")
    if any(not row["canonical_id"].strip() for row in records):
        raise ValueError("canonical_id no puede estar vacío")
    if len({row["canonical_id"] for row in records}) != len(records):
        raise ValueError("canonical_id debe ser único")

    works_by_doi, works_by_id, cache_files_scanned = load_openalex_works(cache_dir)
    audited: list[dict[str, str]] = []
    routes: Counter[str] = Counter()
    cache_matches = 0
    for record in records:
        doi = normalize_doi(record.get("doi"))
        work_id = normalize_openalex_id(record.get("openalex_work_id"))
        work = works_by_id.get(work_id) or works_by_doi.get(doi) or {}
        cache_matches += bool(work)
        route = choose_route(record, work)
        routes[route["audit_route"]] += 1
        audited.append(
            {
                "canonical_id": record["canonical_id"],
                "title": record.get("title", ""),
                "year": record.get("year", ""),
                "doi": doi,
                "primary_source": record.get("primary_source", ""),
                "sources": record.get("sources", ""),
                "openalex_work_id": work_id,
                "openalex_is_oa": str((work.get("open_access") or {}).get("is_oa", "")).lower(),
                "openalex_oa_status": str((work.get("open_access") or {}).get("oa_status", "")),
                **route,
                "export_pdf_url": clean_url(record.get("pdf_url")),
                "source_url": clean_url(record.get("url")),
                "network_validation_required": "true",
            }
        )

    direct_routes = {"openalex_best_pdf", "openalex_location_pdf", "export_pdf_url"}
    summary = {
        "audit_type": "local_dry_run_no_network_no_downloads",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "input_path": str(input_path),
        "input_sha256": file_sha256(input_path),
        "records": len(records),
        "canonical_ids_unique": True,
        "records_with_doi": sum(bool(normalize_doi(row.get("doi"))) for row in records),
        "records_with_export_pdf_url": sum(bool(clean_url(row.get("pdf_url"))) for row in records),
        "records_matched_to_cached_openalex_work": cache_matches,
        "records_openalex_is_oa": sum(row["openalex_is_oa"] == "true" for row in audited),
        "direct_pdf_link_candidates": sum(routes[name] for name in direct_routes),
        "openalex_direct_pdf_candidates": routes["openalex_best_pdf"] + routes["openalex_location_pdf"],
        "route_counts": dict(sorted(routes.items())),
        "openalex_cache_files_scanned": cache_files_scanned,
        "openalex_work_payloads": len(works_by_id),
        "limitations": [
            "No network requests were made.",
            "No URL was opened and no file was downloaded.",
            "Candidate URLs are not evidence that a PDF is accessible, valid, complete, or legally reusable.",
            "OpenAlex availability reflects the cached response date and may have changed.",
        ],
    }
    return audited, summary


def write_outputs(output_dir: Path, audited: list[dict[str, str]], summary: dict[str, Any]) -> None:
    output_dir.mkdir(parents=True, exist_ok=False)
    csv_path = output_dir / "full_text_availability_audit.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=OUTPUT_COLUMNS)
        writer.writeheader()
        writer.writerows(audited)
    summary["audit_csv_sha256"] = file_sha256(csv_path)
    (output_dir / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    routes = summary["route_counts"]
    markdown = f"""# Auditoría local de disponibilidad de textos completos

Esta corrida inspeccionó exclusivamente el corpus enriquecido y la caché local de OpenAlex. No realizó solicitudes de red, no abrió enlaces y no descargó documentos.

## Resultado

| Métrica | Conteo |
|---|---:|
| Registros auditados | {summary['records']} |
| Registros con DOI | {summary['records_with_doi']} |
| Coincidencias con la caché OpenAlex | {summary['records_matched_to_cached_openalex_work']} |
| Registros marcados OA por OpenAlex | {summary['records_openalex_is_oa']} |
| Candidatos con enlace PDF directo o de plataforma | {summary['direct_pdf_link_candidates']} |
| OpenAlex: PDF en ubicación preferida | {routes.get('openalex_best_pdf', 0)} |
| OpenAlex: PDF en ubicación alternativa | {routes.get('openalex_location_pdf', 0)} |
| Enlace PDF incluido en el exporte | {routes.get('export_pdf_url', 0)} |
| Página OA sin PDF directo | {routes.get('openalex_oa_landing', 0)} |
| Solo resolutor DOI | {routes.get('doi_landing_only', 0)} |
| Solo página de la fuente | {routes.get('source_landing_only', 0)} |
| Sin ruta documental local | {routes.get('no_document_route', 0)} |

## Interpretación

Los enlaces son candidatos pendientes de comprobación. Esta auditoría no demuestra recuperación, acceso, licencia, correspondencia bibliográfica ni validez de ningún PDF. Los intentos reales se registrarán posteriormente en `pdf_retrieval_log.csv`.
"""
    (output_dir / "README.md").write_text(markdown, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--openalex-cache", type=Path, default=DEFAULT_CACHE)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    audited, summary = audit_records(args.input, args.openalex_cache)
    write_outputs(args.output_dir, audited, summary)
    print(f"Auditoría creada en {args.output_dir}: {summary['records']} registros")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
