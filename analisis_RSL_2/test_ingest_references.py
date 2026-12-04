import tempfile
import unittest
from pathlib import Path

from ingest_references import (
    LEGACY_FIELDS,
    ROOT,
    InputFile,
    build_groups,
    discover_inputs,
    ingest,
    legacy_projection,
    normalize_doi,
    normalize_text_key,
    validate_headers,
    write_csv,
)


class IngestReferencesTests(unittest.TestCase):
    def test_normalize_doi_accepts_resolver_and_punctuation(self):
        self.assertEqual(("10.1000/abc.1", "valid"), normalize_doi(" DOI: https://doi.org/10.1000/ABC.1. "))

    def test_normalize_doi_preserves_missing_and_invalid_states(self):
        self.assertEqual(("", "missing"), normalize_doi(""))
        self.assertEqual(("", "invalid"), normalize_doi("not-a-doi"))

    def test_title_key_ignores_case_punctuation_and_diacritics(self):
        self.assertEqual(normalize_text_key("Detección: Mango"), normalize_text_key("deteccion mango"))

    def test_ieee_accepts_historical_and_current_header_aliases(self):
        from ingest_references import IEEE_MAP

        for headers in (
            {"title", "Authors", "year", "PDF Link"},
            {"Document Title", "Authors", "Publication Year", "PDF Link"},
        ):
            validate_headers("ieee", headers, IEEE_MAP)

    def test_conflicting_dois_are_not_merged_by_title(self):
        base = {
            "source": "IEEE",
            "source_id_key": "",
            "title_author_year_key": "same|author|2025",
        }
        records = [
            dict(base, record_id="one", doi="10.1000/one"),
            dict(base, record_id="two", doi="10.1000/two"),
        ]
        groups, candidates = build_groups(records)
        self.assertEqual(2, len(groups))
        self.assertEqual("conflicting_valid_doi", candidates[0]["reason"])

    def test_legacy_projection_has_stable_schema(self):
        record = {"primary_source": "Scopus", "record_count": 1, "sources": "Scopus"}
        row = legacy_projection([record])[0]
        self.assertEqual(list(LEGACY_FIELDS), list(row))

    def test_pipe_csv_round_trip_header(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "out.csv"
            write_csv(path, [{"a": "x|y", "b": "line\ntwo"}], ("a", "b"), delimiter="|")
            text = path.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("a|b\n"))
        self.assertIn('"x|y"', text)

    def test_discovers_exports_in_versioned_nested_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "definitive" / "v1.0"
            target.mkdir(parents=True)
            export = target / "scopus_v1.0_2026-08-18_part-001.csv"
            export.write_text("Title,Year,Authors,EID\nExample,2026,A,2-s2.0-1\n", encoding="utf-8")
            (target / "README.md").write_text("instructions", encoding="utf-8")

            inputs = discover_inputs(export_dir=root, include_historical=False, export_log=root / "missing.csv")

        self.assertEqual([export.resolve()], [item.path for item in inputs])

    def test_definitive_v19_integration(self):
        export_dir = ROOT / "csv/search_exports/definitive/v1.9"
        if not export_dir.is_dir():
            self.skipTest("Requiere los exportes bibliográficos locales de la corrida v1.9")
        inputs = discover_inputs(export_dir=export_dir, include_historical=False)
        result = ingest(inputs, "test_v19_definitive")

        self.assertEqual(7, len(inputs))
        self.assertEqual(1501, len(result.raw_records))
        self.assertEqual(1124, len(result.unique_records))
        self.assertEqual(377, len(result.normalized_records) - len(result.unique_records))
        self.assertEqual(
            {"IEEE": 89, "ScienceDirect": 310, "Scopus": 653, "Web of Science": 449},
            {
                source: sum(record["source"] == source for record in result.normalized_records)
                for source in ("IEEE", "ScienceDirect", "Scopus", "Web of Science")
            },
        )


if __name__ == "__main__":
    unittest.main()
