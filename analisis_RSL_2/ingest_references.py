"""Ingesta, normaliza y deduplica exportes bibliograficos de la RSL."""

from __future__ import annotations

import argparse
import csv
import hashlib
import html
import json
import os
import re
import shutil
import sys
import unicodedata
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Sequence
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parent
DEFAULT_RUNS = ROOT / "ingestion_runs"
DEFAULT_EXPORTS = ROOT / "csv" / "search_exports"
DEFAULT_LEGACY = ROOT / "referencias_unificado.csv"
DEFAULT_EXPORT_LOG = ROOT / "search_automation" / "search_export_log.csv"

SOURCE_NAMES = {
    "scopus": "Scopus",
    "ieee": "IEEE",
    "wos": "Web of Science",
    "sciencedirect": "ScienceDirect",
}
SOURCE_PRIORITY = {name: index for index, name in enumerate(SOURCE_NAMES.values())}
SUPPORTED_EXTENSIONS = {
    "scopus": {".csv"},
    "ieee": {".csv"},
    "wos": {".xls", ".xlsx"},
    "sciencedirect": {".bib"},
}
HISTORICAL_INPUTS = (
    ("scopus", ROOT / "csv" / "scopus2.csv"),
    ("ieee", ROOT / "csv" / "ieee2.csv"),
    ("wos", ROOT / "csv" / "wos" / "wos2.xls"),
    (
        "sciencedirect",
        ROOT / "csv" / "science_direct" / "V2_ScienceDirect_citations_1767027974715.bib",
    ),
)

SCOPUS_MAP = {
    "Authors": "authors",
    "Author full names": "author_full_names",
    "author_id": "scopus_author_ids",
    "Title": "title",
    "Year": "year",
    "Source title": "source_title",
    "Volume": "volume",
    "Issue": "issue",
    "art": "article_number",
    "page_start": "page_start",
    "page_end": "page_end",
    "Page count": "page_count",
    "Cited by": "cited_by",
    "DOI": "doi_raw",
    "Link": "url",
    "Abstract": "abstract",
    "Author Keywords": "author_keywords",
    "Index Keywords": "index_keywords",
    "Document Type": "document_type",
    "Publication Stage": "publication_stage",
    "Open Access": "open_access",
    "ISSN": "issn",
    "ISBN": "isbn",
    "PubMed ID": "pubmed_id",
    "Publisher": "publisher",
    "Language of Original Document": "language",
    "EID": "scopus_eid",
    "Source": "source_export_type",
}
IEEE_MAP = {
    "title": "title",
    "Document Title": "title",
    "Authors": "authors",
    "Author Affiliations": "affiliations",
    "source_title": "source_title",
    "Publication Title": "source_title",
    "Date Added To Xplore": "indexed_date",
    "year": "year",
    "Publication Year": "year",
    "volume": "volume",
    "Volume": "volume",
    "Issue": "issue",
    "page_start": "page_start",
    "Start Page": "page_start",
    "page_end": "page_end",
    "End Page": "page_end",
    "abstract": "abstract",
    "Abstract": "abstract",
    "ISSN": "issn",
    "ISBNs": "isbn",
    "DOI": "doi_raw",
    "PDF Link": "pdf_url",
    "author_keywords": "author_keywords",
    "Author Keywords": "author_keywords",
    "index_keywords": "index_keywords",
    "IEEE Terms": "index_keywords",
    "Mesh_Terms": "mesh_terms",
    "Article Citation Count": "cited_by",
    "Reference Count": "reference_count",
    "License": "license",
    "Online Date": "online_date",
    "Issue Date": "publication_date",
    "Meeting Date": "meeting_date",
    "Publisher": "publisher",
    "Document Identifier": "document_collection",
}
WOS_MAP = {
    "Authors": "authors",
    "Author Full Names": "author_full_names",
    "Article Title": "title",
    "Source Title": "source_title",
    "Book Series Title": "series_title",
    "Language": "language",
    "Document Type": "document_type",
    "Author Keywords": "author_keywords",
    "Keywords Plus": "index_keywords",
    "Abstract": "abstract",
    "Affiliations": "affiliations",
    "Researcher Ids": "researcher_ids",
    "ORCIDs": "author_orcids",
    "Times Cited, WoS Core": "cited_by",
    "Publisher": "publisher",
    "ISSN": "issn",
    "eISSN": "eissn",
    "ISBN": "isbn",
    "Publication Date": "publication_date",
    "Publication Year": "year",
    "Volume": "volume",
    "Issue": "issue",
    "page_start": "page_start",
    "page_end": "page_end",
    "Article Number": "article_number",
    "DOI": "doi_raw",
    "DOI Link": "doi_url_raw",
    "Number of Pages": "page_count",
    "Pubmed Id": "pubmed_id",
    "Open Access Designations": "open_access",
    "Date of Export": "source_export_date",
    "UT (Unique WOS ID)": "wos_uid",
    "Web of Science Record": "url",
}
REQUIRED_HEADERS = {
    "scopus": {"Authors", "Title", "Year", "EID"},
    "ieee": {"title", "Authors", "year", "PDF Link"},
    "wos": {"Authors", "Article Title", "Publication Year", "UT (Unique WOS ID)"},
}

NORMALIZED_FIELDS = (
    "record_id",
    "source",
    "source_file",
    "source_file_sha256",
    "source_row",
    "search_run_id",
    "export_date",
    "source_id",
    "scopus_eid",
    "scopus_author_ids",
    "ieee_arnumber",
    "wos_uid",
    "sciencedirect_pii",
    "bibtex_key",
    "title",
    "authors",
    "author_full_names",
    "first_author",
    "year",
    "publication_date",
    "source_title",
    "series_title",
    "volume",
    "issue",
    "article_number",
    "page_start",
    "page_end",
    "page_count",
    "cited_by",
    "doi_raw",
    "doi",
    "doi_status",
    "doi_url",
    "url",
    "pdf_url",
    "abstract",
    "author_keywords",
    "index_keywords",
    "document_type",
    "publication_stage",
    "open_access",
    "language",
    "issn",
    "eissn",
    "isbn",
    "pubmed_id",
    "publisher",
    "affiliations",
    "author_orcids",
    "title_normalized",
    "first_author_normalized",
    "year_normalized",
    "source_id_key",
    "title_author_year_key",
)

MERGE_FIELDS = tuple(
    field
    for field in NORMALIZED_FIELDS
    if field
    not in {
        "record_id",
        "source",
        "source_file",
        "source_file_sha256",
        "source_row",
        "search_run_id",
        "export_date",
        "source_id",
        "doi_status",
        "title_normalized",
        "first_author_normalized",
        "year_normalized",
        "source_id_key",
        "title_author_year_key",
    }
)

LEGACY_FIELDS = (
    "fuente",
    "authors",
    "author_full_names",
    "scopus_author_id",
    "title",
    "year",
    "source_title",
    "volume",
    "issue",
    "art",
    "page_start",
    "page_end",
    "page_count",
    "cited_by",
    "DOI",
    "link",
    "abstract",
    "author_keywords",
    "index_keywords",
    "document_type",
    "publication_stage",
    "open_access",
    "source",
    "EID",
    "h_index_autor",
    "h_index_revista",
    "cuartil",
    "author_orcid",
    "issn",
    "cuartil_numerico",
    "h_index_revista_num",
    "h_index_autor_max",
)


@dataclass(frozen=True)
class InputFile:
    source_key: str
    path: Path
    export_date: str = ""
    search_run_id: str = ""
    expected_sha256: str = ""


@dataclass
class IngestionResult:
    inputs: list[dict[str, object]]
    raw_records: list[dict[str, object]]
    normalized_records: list[dict[str, object]]
    unique_records: list[dict[str, object]]
    deduplication_audit: list[dict[str, object]]
    field_merge_audit: list[dict[str, object]]
    dedup_candidates: list[dict[str, object]]
    quality_report: list[dict[str, object]]


class UnionFind:
    def __init__(self, values: Iterable[str]):
        self.parent = {value: value for value in values}

    def find(self, value: str) -> str:
        while self.parent[value] != value:
            self.parent[value] = self.parent[self.parent[value]]
            value = self.parent[value]
        return value

    def union(self, left: str, right: str) -> None:
        left_root, right_root = self.find(left), self.find(right)
        if left_root != right_root:
            self.parent[right_root] = left_root


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def relative_path(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path.resolve())


def load_export_associations(path: Path) -> dict[str, dict[str, str]]:
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    associations: dict[str, dict[str, str]] = {}
    for row in rows:
        for key in (row.get("export_file", ""), row.get("file_name", "")):
            if key:
                associations[key] = row
                associations[Path(key).name] = row
    return associations


def discover_inputs(
    export_dir: Path = DEFAULT_EXPORTS,
    explicit: Sequence[tuple[str, Path]] = (),
    include_historical: bool = True,
    export_log: Path = DEFAULT_EXPORT_LOG,
) -> list[InputFile]:
    candidates: list[tuple[str, Path]] = list(HISTORICAL_INPUTS if include_historical else ())
    if export_dir.exists():
        for path in sorted(item for item in export_dir.rglob("*") if item.is_file()):
            source_key = path.name.split("_", 1)[0].casefold()
            if source_key in SOURCE_NAMES and path.suffix.casefold() in SUPPORTED_EXTENSIONS[source_key]:
                candidates.append((source_key, path))
    candidates.extend(explicit)
    associations = load_export_associations(export_log)
    inputs: list[InputFile] = []
    seen: set[tuple[str, Path]] = set()
    for source_key, path in candidates:
        resolved = path.resolve()
        key = (source_key, resolved)
        if key in seen:
            continue
        seen.add(key)
        if source_key not in SOURCE_NAMES:
            raise ValueError(f"Fuente desconocida: {source_key}")
        if resolved.suffix.casefold() not in SUPPORTED_EXTENSIONS[source_key]:
            raise ValueError(f"Formato no admitido para {source_key}: {resolved.name}")
        if not resolved.exists():
            raise FileNotFoundError(resolved)
        association = associations.get(relative_path(resolved), associations.get(resolved.name, {}))
        inputs.append(
            InputFile(
                source_key,
                resolved,
                association.get("downloaded_at_utc", "")[:10],
                association.get("search_run_id", ""),
                association.get("sha256", ""),
            )
        )
    return inputs


def validate_headers(source_key: str, headers: Iterable[str], mapping: dict[str, str]) -> list[str]:
    actual = set(headers)
    if source_key == "ieee":
        groups = (
            {"title", "Document Title"},
            {"Authors"},
            {"year", "Publication Year"},
            {"PDF Link"},
        )
        missing = {"/".join(sorted(group)) for group in groups if not actual.intersection(group)}
    else:
        missing = REQUIRED_HEADERS.get(source_key, set()) - actual
    if missing:
        raise ValueError(f"{source_key}: faltan columnas obligatorias: {', '.join(sorted(missing))}")
    return sorted(actual - mapping.keys())


def clean_value(value: object) -> str:
    if value is None:
        return ""
    text = str(value).strip()
    return "" if text.casefold() in {"nan", "none", "<na>"} else text


def read_tabular(input_file: InputFile, mapping: dict[str, str]) -> tuple[list[dict[str, str]], list[str]]:
    path = input_file.path
    if path.suffix.casefold() == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            headers = reader.fieldnames or []
            unknown = validate_headers(input_file.source_key, headers, mapping)
            rows = [{key: clean_value(value) for key, value in row.items()} for row in reader]
        return rows, unknown

    try:
        import pandas as pd
    except ImportError as exc:
        raise RuntimeError("La lectura de WoS requiere pandas y xlrd/openpyxl") from exc
    frame = pd.read_excel(path, dtype=str, keep_default_na=False)
    unknown = validate_headers(input_file.source_key, frame.columns, mapping)
    return [
        {key: clean_value(value) for key, value in row.items()}
        for row in frame.to_dict(orient="records")
    ], unknown


def read_bibtex(input_file: InputFile) -> tuple[list[dict[str, str]], list[str]]:
    try:
        import bibtexparser
    except ImportError as exc:
        raise RuntimeError("La lectura de ScienceDirect requiere bibtexparser") from exc
    with input_file.path.open(encoding="utf-8") as stream:
        database = bibtexparser.load(stream)
    rows = [{key: clean_value(value) for key, value in entry.items()} for entry in database.entries]
    known = {
        "ID",
        "ENTRYTYPE",
        "title",
        "author",
        "journal",
        "booktitle",
        "editor",
        "year",
        "volume",
        "number",
        "pages",
        "doi",
        "url",
        "abstract",
        "keywords",
        "issn",
        "isbn",
        "publisher",
        "series",
        "note",
    }
    unknown = sorted({key for row in rows for key in row} - known)
    return rows, unknown


def normalize_doi(value: object) -> tuple[str, str]:
    text = unicodedata.normalize("NFKC", html.unescape(clean_value(value)))
    if not text:
        return "", "missing"
    text = unquote(text).strip(" \t\r\n{}\"")
    for _ in range(2):
        text = re.sub(r"^(?:doi\s*:\s*|https?://(?:dx\.)?doi\.org/)", "", text, flags=re.I)
    text = re.sub(r"\s+", "", text).rstrip(".,;:")
    for closing, opening in ((")", "("), ("]", "["), ("}", "{")):
        while text.endswith(closing) and text.count(closing) > text.count(opening):
            text = text[:-1]
    text = text.casefold()
    if re.fullmatch(r"10\.\d{4,9}/[^\s<>\"|]+", text):
        return text, "valid"
    return "", "invalid"


def normalize_text_key(value: object) -> str:
    text = unicodedata.normalize("NFKD", html.unescape(clean_value(value))).casefold()
    text = "".join(character for character in text if not unicodedata.combining(character))
    text = re.sub(r"[^\w]+", " ", text, flags=re.UNICODE)
    return " ".join(text.split())


def first_author(authors: str, source_key: str) -> str:
    if not authors:
        return ""
    first = re.split(r"\s+and\s+|;", authors, maxsplit=1, flags=re.I)[0].strip()
    if "," in first:
        return first.split(",", 1)[0].strip()
    tokens = [token for token in re.split(r"\s+", first) if token]
    return tokens[-1].strip(".,") if tokens else ""


def normalize_year(value: object) -> str:
    match = re.fullmatch(r"\s*(\d{4})(?:\.0)?\s*", clean_value(value))
    if not match:
        return ""
    year = int(match.group(1))
    return str(year) if 1500 <= year <= datetime.now().year + 2 else ""


def parse_pages(value: str) -> tuple[str, str]:
    parts = re.split(r"\s*(?:--|[-–—])\s*", value, maxsplit=1)
    return (parts[0], parts[1]) if len(parts) == 2 else (value, "")


def source_identifiers(source_key: str, values: dict[str, str]) -> dict[str, str]:
    identifiers = {
        "source_id": "",
        "scopus_eid": values.get("scopus_eid", ""),
        "ieee_arnumber": "",
        "wos_uid": values.get("wos_uid", ""),
        "sciencedirect_pii": "",
        "bibtex_key": values.get("bibtex_key", ""),
    }
    if source_key == "scopus":
        identifiers["source_id"] = identifiers["scopus_eid"]
    elif source_key == "ieee":
        match = re.search(r"arnumber=(\d+)", values.get("pdf_url", ""), re.I)
        identifiers["ieee_arnumber"] = match.group(1) if match else ""
        identifiers["source_id"] = identifiers["ieee_arnumber"]
    elif source_key == "wos":
        identifiers["source_id"] = identifiers["wos_uid"]
    else:
        match = re.search(r"/pii/([^/?#]+)", values.get("url", ""), re.I)
        identifiers["sciencedirect_pii"] = match.group(1) if match else ""
        identifiers["source_id"] = identifiers["sciencedirect_pii"] or identifiers["bibtex_key"]
    return identifiers


def map_sciencedirect(row: dict[str, str]) -> dict[str, str]:
    page_start, page_end = parse_pages(row.get("pages", ""))
    return {
        "bibtex_key": row.get("ID", ""),
        "title": row.get("title", ""),
        "authors": row.get("author", ""),
        "source_title": row.get("journal", "") or row.get("booktitle", ""),
        "series_title": row.get("series", ""),
        "year": row.get("year", ""),
        "volume": row.get("volume", ""),
        "issue": row.get("number", ""),
        "page_start": page_start,
        "page_end": page_end,
        "doi_raw": row.get("doi", ""),
        "url": row.get("url", ""),
        "abstract": row.get("abstract", ""),
        "author_keywords": row.get("keywords", ""),
        "issn": row.get("issn", ""),
        "isbn": row.get("isbn", ""),
        "publisher": row.get("publisher", ""),
        "document_type": row.get("ENTRYTYPE", ""),
    }


def normalize_record(
    source_key: str,
    source_file: str,
    file_hash: str,
    source_row: int,
    row: dict[str, str],
    search_run_id: str,
    export_date: str,
) -> tuple[dict[str, str], dict[str, object]]:
    mapping = {"scopus": SCOPUS_MAP, "ieee": IEEE_MAP, "wos": WOS_MAP}.get(source_key)
    if mapping is None:
        values = map_sciencedirect(row)
    else:
        values: dict[str, str] = {}
        for origin, destination in mapping.items():
            if row.get(origin, "") and not values.get(destination):
                values[destination] = row[origin]
    identifiers = source_identifiers(source_key, values)
    doi, doi_status = normalize_doi(values.get("doi_raw", ""))
    title_key = normalize_text_key(values.get("title", ""))
    author = first_author(values.get("authors", ""), source_key)
    author_key = normalize_text_key(author).replace(" ", "")
    year = normalize_year(values.get("year", ""))
    record_id = hashlib.sha256(f"{SOURCE_NAMES[source_key]}|{file_hash}|{source_row}".encode()).hexdigest()
    normalized = {field: "" for field in NORMALIZED_FIELDS}
    normalized.update(values)
    normalized.update(identifiers)
    normalized.update(
        {
            "record_id": record_id,
            "source": SOURCE_NAMES[source_key],
            "source_file": source_file,
            "source_file_sha256": file_hash,
            "source_row": str(source_row),
            "search_run_id": search_run_id,
            "export_date": export_date or values.get("source_export_date", ""),
            "first_author": author,
            "year": year,
            "doi": doi,
            "doi_status": doi_status,
            "doi_url": f"https://doi.org/{doi}" if doi else "",
            "title_normalized": title_key,
            "first_author_normalized": author_key,
            "year_normalized": year,
            "source_id_key": f"{source_key}:{identifiers['source_id'].casefold()}"
            if identifiers["source_id"]
            else "",
            "title_author_year_key": f"{title_key}|{author_key}|{year}"
            if title_key and author_key and year
            else "",
        }
    )
    raw = {
        "record_id": record_id,
        "source": SOURCE_NAMES[source_key],
        "source_file": source_file,
        "source_file_sha256": file_hash,
        "source_row": source_row,
        "source_record_id_raw": identifiers["source_id"],
        "search_run_id": search_run_id,
        "export_date": normalized["export_date"],
        "raw_payload_json": json.dumps(row, ensure_ascii=False, sort_keys=True),
    }
    return normalized, raw


def read_input(input_file: InputFile) -> tuple[list[dict[str, str]], list[dict[str, object]], dict[str, object]]:
    file_hash = sha256(input_file.path)
    if input_file.expected_sha256 and file_hash != input_file.expected_sha256:
        raise ValueError(
            f"Hash distinto al registrado para {input_file.path.name}: "
            f"{file_hash} != {input_file.expected_sha256}"
        )
    if input_file.source_key == "sciencedirect":
        rows, unknown = read_bibtex(input_file)
    else:
        mapping = {"scopus": SCOPUS_MAP, "ieee": IEEE_MAP, "wos": WOS_MAP}[input_file.source_key]
        rows, unknown = read_tabular(input_file, mapping)
    normalized, raw = [], []
    for source_row, row in enumerate(rows, start=1):
        item, raw_item = normalize_record(
            input_file.source_key,
            relative_path(input_file.path),
            file_hash,
            source_row,
            row,
            input_file.search_run_id,
            input_file.export_date,
        )
        normalized.append(item)
        raw.append(raw_item)
    manifest = {
        "source": SOURCE_NAMES[input_file.source_key],
        "path": relative_path(input_file.path),
        "sha256": file_hash,
        "bytes": input_file.path.stat().st_size,
        "format": input_file.path.suffix.casefold().lstrip("."),
        "export_date": input_file.export_date,
        "search_run_id": input_file.search_run_id,
        "records_parsed": len(rows),
        "unknown_headers": unknown,
    }
    return normalized, raw, manifest


def conflicting_dois(records: Sequence[dict[str, str]]) -> bool:
    return len({record["doi"] for record in records if record["doi"]}) > 1


def build_groups(records: list[dict[str, str]]) -> tuple[list[list[dict[str, str]]], list[dict[str, str]]]:
    by_id = {record["record_id"]: record for record in records}
    union = UnionFind(by_id)
    candidates: list[dict[str, str]] = []
    for field, rule in (("doi", "doi"), ("source_id_key", "source_id"), ("title_author_year_key", "title_author_year")):
        index: dict[str, list[dict[str, str]]] = defaultdict(list)
        for record in records:
            if record[field]:
                index[record[field]].append(record)
        for key, members in index.items():
            if len(members) < 2:
                continue
            if rule != "doi" and conflicting_dois(members):
                candidates.append(
                    {
                        "rule": rule,
                        "match_key": key,
                        "record_ids": "; ".join(sorted(record["record_id"] for record in members)),
                        "dois": "; ".join(sorted({record["doi"] for record in members if record["doi"]})),
                        "reason": "conflicting_valid_doi",
                    }
                )
                continue
            first = members[0]["record_id"]
            for member in members[1:]:
                union.union(first, member["record_id"])
    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
    for record in records:
        grouped[union.find(record["record_id"])].append(record)
    groups = sorted(grouped.values(), key=lambda group: min(item["record_id"] for item in group))
    return groups, candidates


def split_keywords(value: str) -> list[str]:
    return [item.strip() for item in re.split(r"\s*;\s*|\s*,\s*", value) if item.strip()]


def merge_field(field: str, members: list[dict[str, str]]) -> tuple[str, str, str]:
    values = [(member, clean_value(member.get(field, ""))) for member in members]
    values = [(member, value) for member, value in values if value]
    if not values:
        return "", "", "empty"
    if field in {"author_keywords", "index_keywords", "author_orcids", "issn", "eissn", "isbn"}:
        result: list[str] = []
        seen: set[str] = set()
        for _, value in sorted(values, key=lambda pair: (SOURCE_PRIORITY[pair[0]["source"]], pair[0]["record_id"])):
            for item in split_keywords(value):
                key = normalize_text_key(item)
                if key and key not in seen:
                    seen.add(key)
                    result.append(item)
        return "; ".join(result), values[0][0]["record_id"], "ordered_union"
    if field == "cited_by":
        numeric = [(member, value) for member, value in values if re.fullmatch(r"\d+(?:\.0)?", value)]
        if numeric:
            selected = max(numeric, key=lambda pair: int(float(pair[1])))
            return str(int(float(selected[1]))), selected[0]["record_id"], "maximum_reported"
    if field in {"abstract", "authors", "author_full_names", "title"}:
        selected = max(
            values,
            key=lambda pair: (len(pair[1]), -SOURCE_PRIORITY[pair[0]["source"]], pair[0]["record_id"]),
        )
        return selected[1], selected[0]["record_id"], "most_complete_text"
    selected = min(values, key=lambda pair: (SOURCE_PRIORITY[pair[0]["source"]], pair[0]["record_id"]))
    return selected[1], selected[0]["record_id"], "source_priority"


def merge_groups(
    groups: list[list[dict[str, str]]], run_id: str
) -> tuple[list[dict[str, object]], list[dict[str, object]], list[dict[str, object]]]:
    unique_records, dedup_audit, field_audit = [], [], []
    for members in groups:
        ordered = sorted(members, key=lambda item: (SOURCE_PRIORITY[item["source"]], item["record_id"]))
        primary = ordered[0]
        identity = primary["doi"] or primary["source_id_key"] or primary["title_author_year_key"] or primary["record_id"]
        canonical_id = "ref_" + hashlib.sha256(identity.encode()).hexdigest()[:24]
        merged: dict[str, object] = {
            "canonical_id": canonical_id,
            "primary_record_id": primary["record_id"],
            "primary_source": primary["source"],
            "member_record_ids": "; ".join(item["record_id"] for item in ordered),
            "source_count": len({item["source"] for item in ordered}),
            "record_count": len(ordered),
            "sources": "; ".join(dict.fromkeys(item["source"] for item in ordered)),
            "source_ids": "; ".join(dict.fromkeys(item["source_id"] for item in ordered if item["source_id"])),
            "source_files": "; ".join(dict.fromkeys(item["source_file"] for item in ordered)),
            "search_run_ids": "; ".join(dict.fromkeys(item["search_run_id"] for item in ordered if item["search_run_id"])),
            "dedup_rules": "doi" if len(ordered) > 1 and primary["doi"] else "singleton",
            "has_merge_conflict": conflicting_dois(ordered),
        }
        for field in MERGE_FIELDS:
            value, selected_record, rule = merge_field(field, ordered)
            merged[field] = value
            distinct = sorted({clean_value(item.get(field, "")) for item in ordered if clean_value(item.get(field, ""))})
            if len(ordered) > 1 and distinct:
                for item in ordered:
                    candidate = clean_value(item.get(field, ""))
                    if candidate:
                        field_audit.append(
                            {
                                "canonical_id": canonical_id,
                                "field": field,
                                "selected_value": value,
                                "selected_record_id": selected_record,
                                "selection_rule": rule,
                                "candidate_record_id": item["record_id"],
                                "candidate_source": item["source"],
                                "candidate_value": candidate,
                                "candidate_selected": item["record_id"] == selected_record,
                                "conflict": len(distinct) > 1,
                            }
                        )
        unique_records.append(merged)
        match_rule = "doi" if len(ordered) > 1 and primary["doi"] else "singleton"
        for item in ordered:
            dedup_audit.append(
                {
                    "canonical_id": canonical_id,
                    "member_record_id": item["record_id"],
                    "member_source": item["source"],
                    "member_source_id": item["source_id"],
                    "member_doi": item["doi"],
                    "is_primary": item["record_id"] == primary["record_id"],
                    "matched_by": match_rule,
                    "match_key": primary["doi"] if match_rule == "doi" else "",
                    "decision": "merged_automatic" if len(ordered) > 1 else "retained_unique",
                    "group_size": len(ordered),
                    "conflicting_valid_dois": conflicting_dois(ordered),
                    "run_id": run_id,
                }
            )
    unique_records.sort(key=lambda item: (clean_value(item.get("doi", "")), clean_value(item.get("title", ""))))
    return unique_records, dedup_audit, field_audit


def make_quality_report(
    inputs: list[dict[str, object]], normalized: list[dict[str, str]], unique: list[dict[str, object]]
) -> list[dict[str, object]]:
    source_counts = Counter(record["source"] for record in normalized)
    source_unique = Counter(record["primary_source"] for record in unique)
    invalid_doi = sum(record["doi_status"] == "invalid" for record in normalized)
    metrics: list[tuple[str, object, str]] = [
        ("files_ingested", len(inputs), "ok"),
        ("records_parsed", len(normalized), "ok"),
        ("missing_title", sum(not record["title"] for record in normalized), "ok"),
        ("missing_year", sum(not record["year"] for record in normalized), "ok"),
        ("missing_doi", sum(record["doi_status"] == "missing" for record in normalized), "ok"),
        ("invalid_doi", invalid_doi, "ok" if invalid_doi == 0 else "review"),
        ("valid_doi", sum(record["doi_status"] == "valid" for record in normalized), "ok"),
        ("unique_doi", len({record["doi"] for record in normalized if record["doi"]}), "ok"),
        ("duplicate_records_merged", len(normalized) - len(unique), "ok"),
        ("unique_records", len(unique), "ok"),
    ]
    report = [
        {"scope": "all", "source": "", "metric": metric, "value": value, "status": status, "details": ""}
        for metric, value, status in metrics
    ]
    for source in SOURCE_NAMES.values():
        report.extend(
            (
                {"scope": "source", "source": source, "metric": "records_parsed", "value": source_counts[source], "status": "ok", "details": ""},
                {"scope": "source", "source": source, "metric": "primary_unique_records", "value": source_unique[source], "status": "ok", "details": ""},
            )
        )
    return report


def ingest(inputs: Sequence[InputFile], run_id: str) -> IngestionResult:
    normalized, raw, manifests = [], [], []
    for input_file in inputs:
        input_normalized, input_raw, manifest = read_input(input_file)
        normalized.extend(input_normalized)
        raw.extend(input_raw)
        manifests.append(manifest)
    groups, candidates = build_groups(normalized)
    unique, dedup_audit, field_audit = merge_groups(groups, run_id)
    quality = make_quality_report(manifests, normalized, unique)
    if len(dedup_audit) != len(normalized):
        raise RuntimeError("La auditoria de deduplicacion no cubre todos los registros")
    if sum(int(item["record_count"]) for item in unique) != len(normalized):
        raise RuntimeError("Los grupos deduplicados no reconcilian con la entrada")
    return IngestionResult(manifests, raw, normalized, unique, dedup_audit, field_audit, candidates, quality)


def write_csv(path: Path, rows: Sequence[dict[str, object]], fieldnames: Sequence[str] | None = None, delimiter: str = ",") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if fieldnames is None:
        fieldnames = list(rows[0]) if rows else []
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(
            stream,
            fieldnames=fieldnames,
            delimiter=delimiter,
            extrasaction="ignore",
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(rows)


def legacy_projection(unique_records: Sequence[dict[str, object]]) -> list[dict[str, object]]:
    rows = []
    for item in unique_records:
        rows.append(
            {
                "fuente": item["primary_source"],
                "authors": item.get("authors", ""),
                "author_full_names": item.get("author_full_names", ""),
                "scopus_author_id": item.get("scopus_author_ids", ""),
                "title": item.get("title", ""),
                "year": item.get("year", ""),
                "source_title": item.get("source_title", ""),
                "volume": item.get("volume", ""),
                "issue": item.get("issue", ""),
                "art": item.get("article_number", ""),
                "page_start": item.get("page_start", ""),
                "page_end": item.get("page_end", ""),
                "page_count": item.get("page_count", ""),
                "cited_by": item.get("cited_by", ""),
                "DOI": item.get("doi", ""),
                "link": item.get("url", ""),
                "abstract": item.get("abstract", ""),
                "author_keywords": item.get("author_keywords", ""),
                "index_keywords": item.get("index_keywords", ""),
                "document_type": item.get("document_type", ""),
                "publication_stage": item.get("publication_stage", ""),
                "open_access": item.get("open_access", ""),
                "source": "; ".join(filter(None, [clean_value(item.get("sources", ""))])),
                "EID": item.get("scopus_eid", ""),
                "h_index_autor": "",
                "h_index_revista": "",
                "cuartil": "",
                "author_orcid": item.get("author_orcids", ""),
                "issn": item.get("issn", ""),
                "cuartil_numerico": "",
                "h_index_revista_num": "",
                "h_index_autor_max": "",
            }
        )
    return rows


def write_outputs(result: IngestionResult, run_dir: Path, run_id: str, publish_legacy: bool) -> None:
    run_dir.mkdir(parents=True, exist_ok=False)
    write_csv(run_dir / "raw_records.csv", result.raw_records)
    write_csv(run_dir / "normalized_records.csv", result.normalized_records, NORMALIZED_FIELDS)
    write_csv(run_dir / "unique_records.csv", result.unique_records)
    write_csv(run_dir / "deduplication_audit.csv", result.deduplication_audit)
    write_csv(run_dir / "field_merge_audit.csv", result.field_merge_audit)
    write_csv(run_dir / "quality_report.csv", result.quality_report)
    if result.dedup_candidates:
        write_csv(run_dir / "dedup_candidates.csv", result.dedup_candidates)
    legacy = legacy_projection(result.unique_records)
    legacy_run_path = run_dir / "referencias_unificado.csv"
    write_csv(legacy_run_path, legacy, LEGACY_FIELDS, delimiter="|")
    manifest = {
        "schema_version": "1.0",
        "run_id": run_id,
        "finished_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "success",
        "python_version": sys.version.split()[0],
        "mapping_version": "1",
        "deduplication_version": "1",
        "inputs": result.inputs,
        "counts": {
            "raw_records": len(result.raw_records),
            "normalized_records": len(result.normalized_records),
            "unique_records": len(result.unique_records),
            "duplicates_merged": len(result.normalized_records) - len(result.unique_records),
        },
        "outputs": [],
    }
    for output in sorted(path for path in run_dir.iterdir() if path.is_file()):
        manifest["outputs"].append({"path": output.name, "sha256": sha256(output), "bytes": output.stat().st_size})
    (run_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if publish_legacy:
        temporary = DEFAULT_LEGACY.with_suffix(".csv.tmp")
        shutil.copyfile(legacy_run_path, temporary)
        os.replace(temporary, DEFAULT_LEGACY)


def parse_input(value: str) -> tuple[str, Path]:
    if "=" not in value:
        raise argparse.ArgumentTypeError("Use SOURCE=PATH")
    source, path = value.split("=", 1)
    source = source.casefold()
    if source not in SOURCE_NAMES:
        raise argparse.ArgumentTypeError(f"Fuente desconocida: {source}")
    return source, Path(path)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", action="append", type=parse_input, default=[])
    parser.add_argument("--no-historical", action="store_true")
    parser.add_argument("--no-discover", action="store_true")
    parser.add_argument("--export-dir", type=Path, default=DEFAULT_EXPORTS)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_RUNS)
    parser.add_argument("--run-id")
    parser.add_argument("--no-publish-legacy", action="store_true")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    run_id = args.run_id or datetime.now(timezone.utc).strftime("ingest_%Y%m%dT%H%M%S%fZ")
    inputs = discover_inputs(
        export_dir=Path("/nonexistent") if args.no_discover else args.export_dir,
        explicit=args.input,
        include_historical=not args.no_historical,
    )
    if not inputs:
        raise ValueError("No se encontraron exportes para ingerir")
    result = ingest(inputs, run_id)
    run_dir = args.output_dir / run_id
    write_outputs(result, run_dir, run_id, not args.no_publish_legacy)
    print(f"Ingesta completada: {len(result.raw_records)} registros -> {len(result.unique_records)} unicos")
    print(f"Artefactos: {run_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
