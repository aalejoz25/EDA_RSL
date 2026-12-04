"""Enrich a deduplicated RSL corpus without modifying its canonical input."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import statistics
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import quote

import pandas as pd
import requests


REQUIRED_COLUMNS = {"canonical_id", "title", "doi", "source_title", "issn", "eissn"}
USER_AGENT = "EDA-RSL-metadata-enrichment/1.0"
AUTHOR_COLUMNS = [
    "canonical_id",
    "author_position",
    "author_name",
    "openalex_author_id",
    "orcid",
    "h_index",
    "works_count",
    "cited_by_count",
    "status",
    "retrieved_at",
]
JOURNAL_COLUMNS = [
    "openalex_source_id",
    "display_name",
    "source_type",
    "issn_l",
    "issns",
    "h_index",
    "works_count",
    "cited_by_count",
    "sjr",
    "sjr_best_quartile",
    "sjr_year",
    "sjr_title",
    "sjr_issn",
    "openalex_status",
    "sjr_status",
    "retrieved_at",
]
LOG_COLUMNS = [
    "canonical_id",
    "entity_type",
    "entity_id",
    "service",
    "endpoint",
    "status",
    "http_status",
    "cache_hit",
    "retrieved_at",
    "message",
]
UNRESOLVED_COLUMNS = [
    "canonical_id",
    "entity_type",
    "lookup_value",
    "reason",
    "details",
]
ENRICHED_COLUMNS = [
    "enrichment_run_id",
    "metrics_retrieved_at",
    "crossref_status",
    "crossref_source_title",
    "crossref_issns",
    "crossref_published_online",
    "crossref_published_print",
    "openalex_status",
    "openalex_work_id",
    "openalex_cited_by_count",
    "openalex_is_oa",
    "openalex_oa_status",
    "openalex_source_id",
    "openalex_source_name",
    "journal_issn_l",
    "journal_issns_enriched",
    "author_h_index_max",
    "author_h_index_mean",
    "author_h_index_median",
    "author_h_index_count",
    "author_count_openalex",
    "journal_h_index_openalex",
    "journal_sjr",
    "journal_sjr_best_quartile",
    "journal_sjr_year",
    "journal_metric_source",
]


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalize_doi(value: Any) -> str:
    text = str(value or "").strip().lower()
    text = re.sub(r"^(?:doi:\s*|https?://(?:dx\.)?doi\.org/)", "", text)
    return text.rstrip(".,;:()[]{} ") if text.startswith("10.") and "/" in text else ""


def normalize_issn(value: Any) -> str:
    text = re.sub(r"[^0-9Xx]", "", str(value or ""))
    if len(text) != 8:
        return ""
    return f"{text[:4]}-{text[4:].upper()}"


def split_issns(*values: Any) -> list[str]:
    result: list[str] = []
    for value in values:
        if isinstance(value, list):
            candidates = value
        else:
            candidates = re.split(r"[,;|]", str(value or ""))
        for candidate in candidates:
            issn = normalize_issn(candidate)
            if issn and issn not in result:
                result.append(issn)
    return result


def openalex_id(value: Any) -> str:
    return str(value or "").rstrip("/").split("/")[-1]


def first_value(value: Any) -> str:
    if isinstance(value, list):
        return str(value[0]) if value else ""
    return str(value or "")


@dataclass
class ApiResult:
    status: str
    http_status: int | None
    payload: dict[str, Any] | None
    cache_hit: bool
    retrieved_at: str
    message: str = ""


class CachedJsonClient:
    """HTTP JSON client with persistent successful/404 caching and backoff."""

    def __init__(
        self,
        cache_dir: Path,
        *,
        mailto: str = "",
        api_key: str = "",
        delay: float = 0.05,
        retries: int = 3,
        session: requests.Session | None = None,
    ) -> None:
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.mailto = mailto
        self.api_key = api_key
        self.delay = delay
        self.retries = retries
        self.session = session or requests.Session()
        agent = USER_AGENT + (f" (mailto:{mailto})" if mailto else "")
        self.session.headers.update({"User-Agent": agent, "Accept": "application/json"})

    def _cache_path(self, service: str, key: str) -> Path:
        digest = hashlib.sha256(key.encode("utf-8")).hexdigest()
        directory = self.cache_dir / service
        directory.mkdir(parents=True, exist_ok=True)
        return directory / f"{digest}.json"

    def get(self, service: str, url: str, *, key: str, params: dict[str, str] | None = None) -> ApiResult:
        cache_path = self._cache_path(service, key)
        if cache_path.is_file():
            cached = json.loads(cache_path.read_text(encoding="utf-8"))
            return ApiResult(
                status=cached["status"],
                http_status=cached.get("http_status"),
                payload=cached.get("payload"),
                cache_hit=True,
                retrieved_at=cached["retrieved_at"],
                message=cached.get("message", ""),
            )

        query = dict(params or {})
        if service == "crossref" and self.mailto:
            query["mailto"] = self.mailto
        if service == "openalex" and self.api_key:
            query["api_key"] = self.api_key

        last_message = ""
        for attempt in range(self.retries + 1):
            try:
                response = self.session.get(url, params=query, timeout=30)
                retrieved_at = utc_now()
                if response.status_code == 200:
                    result = ApiResult("ok", 200, response.json(), False, retrieved_at)
                    self._write_cache(cache_path, result)
                    time.sleep(self.delay)
                    return result
                if response.status_code == 404:
                    result = ApiResult("not_found", 404, None, False, retrieved_at)
                    self._write_cache(cache_path, result)
                    time.sleep(self.delay)
                    return result
                last_message = response.text[:300]
                if response.status_code != 429 and response.status_code < 500:
                    return ApiResult("http_error", response.status_code, None, False, retrieved_at, last_message)
                retry_after = response.headers.get("Retry-After", "")
                wait = float(retry_after) if retry_after.replace(".", "", 1).isdigit() else 2**attempt
                time.sleep(min(wait, 30))
            except (requests.RequestException, ValueError) as exc:
                last_message = str(exc)
                if attempt < self.retries:
                    time.sleep(min(2**attempt, 30))

        return ApiResult("error", None, None, False, utc_now(), last_message)

    @staticmethod
    def _write_cache(path: Path, result: ApiResult) -> None:
        path.write_text(
            json.dumps(
                {
                    "status": result.status,
                    "http_status": result.http_status,
                    "payload": result.payload,
                    "retrieved_at": result.retrieved_at,
                    "message": result.message,
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )


def crossref_metadata(payload: dict[str, Any] | None) -> dict[str, Any]:
    message = (payload or {}).get("message", {})
    return {
        "title": first_value(message.get("title")),
        "source_title": first_value(message.get("container-title")),
        "issns": split_issns(message.get("ISSN", [])),
        "published_online": date_parts(message.get("published-online")),
        "published_print": date_parts(message.get("published-print")),
    }


def date_parts(value: Any) -> str:
    parts = (value or {}).get("date-parts", []) if isinstance(value, dict) else []
    if not parts or not parts[0]:
        return ""
    return "-".join(f"{part:02d}" if index else str(part) for index, part in enumerate(parts[0]))


def openalex_work_metadata(payload: dict[str, Any] | None) -> dict[str, Any]:
    work = payload or {}
    location = work.get("primary_location") or {}
    source = location.get("source") or {}
    oa = work.get("open_access") or {}
    authors = []
    for position, authorship in enumerate(work.get("authorships") or [], start=1):
        author = authorship.get("author") or {}
        author_id = openalex_id(author.get("id"))
        if author_id:
            authors.append(
                {
                    "author_position": position,
                    "author_name": author.get("display_name", ""),
                    "openalex_author_id": author_id,
                    "orcid": author.get("orcid", ""),
                }
            )
    return {
        "openalex_work_id": openalex_id(work.get("id")),
        "title": work.get("title", ""),
        "cited_by_count": work.get("cited_by_count"),
        "is_oa": oa.get("is_oa"),
        "oa_status": oa.get("oa_status", ""),
        "source_id": openalex_id(source.get("id")),
        "source_name": source.get("display_name", ""),
        "issn_l": normalize_issn(source.get("issn_l")),
        "issns": split_issns(source.get("issn", [])),
        "authors": authors,
    }


def openalex_author_metadata(payload: dict[str, Any] | None) -> dict[str, Any]:
    author = payload or {}
    stats = author.get("summary_stats") or {}
    return {
        "openalex_author_id": openalex_id(author.get("id")),
        "author_name": author.get("display_name", ""),
        "orcid": author.get("orcid", ""),
        "h_index": stats.get("h_index"),
        "works_count": author.get("works_count"),
        "cited_by_count": author.get("cited_by_count"),
    }


def openalex_source_metadata(payload: dict[str, Any] | None) -> dict[str, Any]:
    source = payload or {}
    stats = source.get("summary_stats") or {}
    return {
        "openalex_source_id": openalex_id(source.get("id")),
        "display_name": source.get("display_name", ""),
        "source_type": source.get("type", ""),
        "issn_l": normalize_issn(source.get("issn_l")),
        "issns": split_issns(source.get("issn", [])),
        "h_index": stats.get("h_index"),
        "works_count": source.get("works_count"),
        "cited_by_count": source.get("cited_by_count"),
    }


def normalized_header(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", value.lower())


def load_scimago(path: Path | None, year: int | None) -> dict[str, dict[str, Any]]:
    if path is None:
        return {}
    if year is None:
        raise ValueError("--scimago-year es obligatorio cuando se usa --scimago-csv")
    frame = pd.read_csv(path, sep=None, engine="python", dtype=str, keep_default_na=False)
    headers = {normalized_header(column): column for column in frame.columns}

    def column(*names: str) -> str | None:
        return next((headers[name] for name in names if name in headers), None)

    title_col = column("title", "sourcetitle")
    issn_col = column("issn", "issns")
    sjr_col = column("sjr")
    quartile_col = column("sjrbestquartile", "bestquartile", "quartile")
    h_index_col = column("hindex")
    if not title_col or not issn_col or not quartile_col:
        raise ValueError("El CSV de SCImago debe contener Title, Issn y SJR Best Quartile")

    by_issn: dict[str, dict[str, Any]] = {}
    for _, row in frame.iterrows():
        quartile = str(row[quartile_col]).strip().upper()
        record = {
            "title": row[title_col],
            "issn": row[issn_col],
            "sjr": row[sjr_col] if sjr_col else "",
            "quartile": quartile if re.fullmatch(r"Q[1-4]", quartile) else "",
            "h_index": row[h_index_col] if h_index_col else "",
            "year": year,
        }
        for issn in split_issns(row[issn_col]):
            by_issn.setdefault(issn, record)
    return by_issn


def log_result(
    logs: list[dict[str, Any]],
    *,
    canonical_id: str,
    entity_type: str,
    entity_id: str,
    service: str,
    endpoint: str,
    result: ApiResult,
) -> None:
    logs.append(
        {
            "canonical_id": canonical_id,
            "entity_type": entity_type,
            "entity_id": entity_id,
            "service": service,
            "endpoint": endpoint,
            "status": result.status,
            "http_status": result.http_status,
            "cache_hit": result.cache_hit,
            "retrieved_at": result.retrieved_at,
            "message": result.message,
        }
    )


def numeric_summary(values: Iterable[Any]) -> tuple[Any, Any, Any]:
    numbers = [float(value) for value in values if value is not None and str(value) != ""]
    if not numbers:
        return "", "", ""
    maximum = max(numbers)
    mean = statistics.fmean(numbers)
    median = statistics.median(numbers)
    return int(maximum), round(mean, 2), round(median, 2)


def enrich_corpus(
    input_path: Path,
    output_dir: Path,
    *,
    run_id: str,
    client: CachedJsonClient,
    scimago: dict[str, dict[str, Any]] | None = None,
    scimago_year: int | None = None,
) -> dict[str, Any]:
    frame = pd.read_csv(input_path, dtype=str, keep_default_na=False)
    missing = sorted(REQUIRED_COLUMNS - set(frame.columns))
    if missing:
        raise ValueError(f"Faltan columnas del corpus canonico: {', '.join(missing)}")
    if frame.empty or frame["canonical_id"].eq("").any() or frame["canonical_id"].duplicated().any():
        raise ValueError("canonical_id debe ser unico y no vacio")
    if output_dir.exists():
        raise FileExistsError(f"El directorio de salida ya existe: {output_dir}")
    output_dir.mkdir(parents=True)

    started_at = utc_now()
    enriched = frame.copy()
    for column in ENRICHED_COLUMNS:
        enriched[column] = pd.Series("", index=enriched.index, dtype=object)
    enriched["enrichment_run_id"] = run_id
    logs: list[dict[str, Any]] = []
    unresolved: list[dict[str, Any]] = []
    author_links: list[dict[str, Any]] = []
    source_links: dict[str, set[str]] = {}
    work_values: dict[str, dict[str, Any]] = {}
    scimago = scimago or {}

    for _, row in frame.iterrows():
        canonical_id = row["canonical_id"]
        doi = normalize_doi(row["doi"])
        if not doi:
            unresolved.append(
                {
                    "canonical_id": canonical_id,
                    "entity_type": "work",
                    "lookup_value": row["title"],
                    "reason": "missing_doi",
                    "details": "No se hizo conciliacion automatica por titulo",
                }
            )
            work_values[canonical_id] = {
                "enrichment_run_id": run_id,
                "crossref_status": "not_queried_missing_doi",
                "openalex_status": "not_queried_missing_doi",
            }
            continue

        crossref_url = f"https://api.crossref.org/works/{quote(doi, safe='')}"
        crossref_result = client.get("crossref", crossref_url, key=f"work:{doi}")
        log_result(
            logs,
            canonical_id=canonical_id,
            entity_type="work",
            entity_id=doi,
            service="crossref",
            endpoint=crossref_url,
            result=crossref_result,
        )
        crossref = crossref_metadata(crossref_result.payload)

        openalex_url = f"https://api.openalex.org/works/{quote(f'doi:{doi}', safe=':')}"
        openalex_result = client.get("openalex", openalex_url, key=f"work:{doi}")
        log_result(
            logs,
            canonical_id=canonical_id,
            entity_type="work",
            entity_id=doi,
            service="openalex",
            endpoint=openalex_url,
            result=openalex_result,
        )
        work = openalex_work_metadata(openalex_result.payload)
        if openalex_result.status != "ok":
            unresolved.append(
                {
                    "canonical_id": canonical_id,
                    "entity_type": "work",
                    "lookup_value": doi,
                    "reason": f"openalex_{openalex_result.status}",
                    "details": openalex_result.message,
                }
            )

        original_issns = split_issns(row.get("issn", ""), row.get("eissn", ""))
        all_issns = split_issns(original_issns, crossref["issns"], work.get("issns", []), work.get("issn_l", ""))
        source_id = work.get("source_id", "")
        if source_id:
            source_links.setdefault(source_id, set()).add(canonical_id)
        for author in work.get("authors", []):
            author_links.append({"canonical_id": canonical_id, **author})
        work_values[canonical_id] = {
            "enrichment_run_id": run_id,
            "metrics_retrieved_at": openalex_result.retrieved_at,
            "crossref_status": crossref_result.status,
            "crossref_source_title": crossref["source_title"],
            "crossref_issns": "; ".join(crossref["issns"]),
            "crossref_published_online": crossref["published_online"],
            "crossref_published_print": crossref["published_print"],
            "openalex_status": openalex_result.status,
            "openalex_work_id": work.get("openalex_work_id", ""),
            "openalex_cited_by_count": work.get("cited_by_count", ""),
            "openalex_is_oa": work.get("is_oa", ""),
            "openalex_oa_status": work.get("oa_status", ""),
            "openalex_source_id": source_id,
            "openalex_source_name": work.get("source_name", ""),
            "journal_issn_l": work.get("issn_l", ""),
            "journal_issns_enriched": "; ".join(all_issns),
        }

    author_ids = sorted({link["openalex_author_id"] for link in author_links})
    authors_by_id: dict[str, dict[str, Any]] = {}
    for author_id in author_ids:
        url = f"https://api.openalex.org/authors/{author_id}"
        result = client.get("openalex", url, key=f"author:{author_id}")
        log_result(
            logs,
            canonical_id="",
            entity_type="author",
            entity_id=author_id,
            service="openalex",
            endpoint=url,
            result=result,
        )
        authors_by_id[author_id] = {**openalex_author_metadata(result.payload), "status": result.status, "retrieved_at": result.retrieved_at}

    author_rows: list[dict[str, Any]] = []
    author_h_by_record: dict[str, list[Any]] = {}
    for link in author_links:
        metric = authors_by_id.get(link["openalex_author_id"], {})
        h_index = metric.get("h_index", "")
        author_h_by_record.setdefault(link["canonical_id"], []).append(h_index)
        author_rows.append(
            {
                **link,
                "author_name": metric.get("author_name") or link["author_name"],
                "orcid": metric.get("orcid") or link["orcid"],
                "h_index": h_index,
                "works_count": metric.get("works_count", ""),
                "cited_by_count": metric.get("cited_by_count", ""),
                "status": metric.get("status", "not_found"),
                "retrieved_at": metric.get("retrieved_at", ""),
            }
        )

    journal_rows: list[dict[str, Any]] = []
    journals_by_id: dict[str, dict[str, Any]] = {}
    for source_id, canonical_ids in sorted(source_links.items()):
        url = f"https://api.openalex.org/sources/{source_id}"
        result = client.get("openalex", url, key=f"source:{source_id}")
        log_result(
            logs,
            canonical_id="",
            entity_type="source",
            entity_id=source_id,
            service="openalex",
            endpoint=url,
            result=result,
        )
        source = openalex_source_metadata(result.payload)
        candidate_issns = split_issns(source.get("issn_l", ""), source.get("issns", []))
        sjr_match = next((scimago[issn] for issn in candidate_issns if issn in scimago), None)
        journal = {
            **source,
            "issns": "; ".join(source.get("issns", [])),
            "sjr": sjr_match.get("sjr", "") if sjr_match else "",
            "sjr_best_quartile": sjr_match.get("quartile", "") if sjr_match else "",
            "sjr_year": sjr_match.get("year", "") if sjr_match else "",
            "sjr_title": sjr_match.get("title", "") if sjr_match else "",
            "sjr_issn": sjr_match.get("issn", "") if sjr_match else "",
            "openalex_status": result.status,
            "sjr_status": "matched_issn" if sjr_match else ("not_provided" if not scimago else "not_found"),
            "retrieved_at": result.retrieved_at,
        }
        journals_by_id[source_id] = journal
        journal_rows.append(journal)
        if scimago and not sjr_match:
            for canonical_id in sorted(canonical_ids):
                unresolved.append(
                    {
                        "canonical_id": canonical_id,
                        "entity_type": "journal",
                        "lookup_value": "; ".join(candidate_issns),
                        "reason": "scimago_issn_not_found",
                        "details": source.get("display_name", ""),
                    }
                )

    for index, row in enriched.iterrows():
        canonical_id = row["canonical_id"]
        values = work_values.get(canonical_id, {})
        for column, value in values.items():
            enriched.at[index, column] = value
        h_values = author_h_by_record.get(canonical_id, [])
        maximum, mean, median = numeric_summary(h_values)
        enriched.at[index, "author_h_index_max"] = maximum
        enriched.at[index, "author_h_index_mean"] = mean
        enriched.at[index, "author_h_index_median"] = median
        enriched.at[index, "author_h_index_count"] = sum(value not in (None, "") for value in h_values)
        enriched.at[index, "author_count_openalex"] = len(h_values)
        source_id = values.get("openalex_source_id", "")
        journal = journals_by_id.get(source_id, {})
        enriched.at[index, "journal_h_index_openalex"] = journal.get("h_index", "")
        enriched.at[index, "journal_sjr"] = journal.get("sjr", "")
        enriched.at[index, "journal_sjr_best_quartile"] = journal.get("sjr_best_quartile", "")
        enriched.at[index, "journal_sjr_year"] = journal.get("sjr_year", "")
        enriched.at[index, "journal_metric_source"] = "SCImago" if journal.get("sjr_status") == "matched_issn" else "OpenAlex"

    author_frame = pd.DataFrame(author_rows, columns=AUTHOR_COLUMNS)
    journal_frame = pd.DataFrame(journal_rows, columns=JOURNAL_COLUMNS)
    log_frame = pd.DataFrame(logs, columns=LOG_COLUMNS)
    unresolved_frame = pd.DataFrame(unresolved, columns=UNRESOLVED_COLUMNS)

    outputs = {
        "enriched_records.csv": enriched,
        "author_metrics.csv": author_frame,
        "journal_metrics.csv": journal_frame,
        "enrichment_log.csv": log_frame,
        "unresolved_matches.csv": unresolved_frame,
    }
    for name, data in outputs.items():
        data.to_csv(output_dir / name, index=False)

    manifest = {
        "run_id": run_id,
        "started_at": started_at,
        "completed_at": utc_now(),
        "input_path": str(input_path),
        "input_sha256": sha256_file(input_path),
        "records": len(enriched),
        "canonical_ids_unique": bool(enriched["canonical_id"].is_unique),
        "records_with_doi": int(enriched["doi"].map(normalize_doi).ne("").sum()),
        "records_matched_openalex": int(enriched.get("openalex_work_id", pd.Series(dtype=str)).fillna("").ne("").sum()),
        "authors_with_h_index": int(pd.to_numeric(author_frame.get("h_index"), errors="coerce").notna().sum()),
        "sources_with_h_index": int(pd.to_numeric(journal_frame.get("h_index"), errors="coerce").notna().sum()),
        "records_with_sjr_quartile": int(enriched.get("journal_sjr_best_quartile", pd.Series(dtype=str)).fillna("").ne("").sum()),
        "scimago_year": scimago_year,
        "scimago_provided": bool(scimago),
        "metric_interpretation": "Indicadores bibliometricos descriptivos; no determinan elegibilidad ni calidad metodologica.",
        "outputs": {},
    }
    for name in outputs:
        manifest["outputs"][name] = {"sha256": sha256_file(output_dir / name), "rows": len(outputs[name])}
    (output_dir / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="unique_records.csv canonico")
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--cache-dir", type=Path, default=Path("enrichment_cache"))
    parser.add_argument("--mailto", default=os.environ.get("CROSSREF_MAILTO", ""))
    parser.add_argument("--openalex-api-key", default=os.environ.get("OPENALEX_API_KEY", ""))
    parser.add_argument("--scimago-csv", type=Path)
    parser.add_argument("--scimago-year", type=int)
    parser.add_argument("--delay", type=float, default=0.05)
    parser.add_argument("--retries", type=int, default=3)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    output_dir = args.output_dir or Path("enrichment_runs") / args.run_id
    scimago = load_scimago(args.scimago_csv, args.scimago_year)
    client = CachedJsonClient(
        args.cache_dir,
        mailto=args.mailto,
        api_key=args.openalex_api_key,
        delay=args.delay,
        retries=args.retries,
    )
    manifest = enrich_corpus(
        args.input,
        output_dir,
        run_id=args.run_id,
        client=client,
        scimago=scimago,
        scimago_year=args.scimago_year,
    )
    print(json.dumps(manifest, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
