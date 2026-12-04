import tempfile
import unittest
from pathlib import Path

import pandas as pd

from analysis_corpus import load_analysis_corpus, select_included_records


class AnalysisCorpusTests(unittest.TestCase):
    def make_corpus(self, directory: str, **overrides: str) -> Path:
        row = {
            "canonical_id": "ref_001",
            "title": "Crop disease severity",
            "year": "2025",
            "authors": "Doe, J. and Roe, A.",
            "source_title": "Agricultural Systems",
            "abstract": "A complete abstract.",
            "document_type": "Article",
            "doi": "10.1000/example",
            "url": "https://example.org/article",
            "sources": "Scopus; Web of Science",
        }
        row.update(overrides)
        path = Path(directory) / "unique_records.csv"
        pd.DataFrame([row]).to_csv(path, index=False)
        return path

    def test_adapts_unique_records_and_preserves_lineage(self):
        with tempfile.TemporaryDirectory() as directory:
            frame, manifest = load_analysis_corpus(self.make_corpus(directory))

        self.assertEqual(frame.loc[0, "Key"], "ref_001")
        self.assertEqual(frame.loc[0, "canonical_id"], "ref_001")
        self.assertEqual(frame.loc[0, "Author"], "Doe, J.; Roe, A.")
        self.assertEqual(frame.loc[0, "sources"], "Scopus; Web of Science")
        self.assertEqual(manifest["records"], 1)
        self.assertEqual(manifest["records_with_abstract"], 1)

    def test_rejects_missing_canonical_identifier(self):
        with tempfile.TemporaryDirectory() as directory:
            path = self.make_corpus(directory, canonical_id="")
            with self.assertRaisesRegex(ValueError, "canonical_id"):
                load_analysis_corpus(path)

    def test_adapts_optional_enrichment_metrics(self):
        with tempfile.TemporaryDirectory() as directory:
            path = self.make_corpus(
                directory,
                enrichment_run_id="enrich_001",
                openalex_work_id="W1",
                author_h_index_max="12",
                author_h_index_median="8",
                journal_h_index_openalex="90",
                journal_sjr="2.1",
                journal_sjr_best_quartile="Q1",
                journal_sjr_year="2024",
            )
            frame, manifest = load_analysis_corpus(path)

        self.assertEqual(frame.loc[0, "Author H-Index Max"], "12")
        self.assertEqual(frame.loc[0, "Journal SJR Quartile"], "Q1")
        self.assertEqual(manifest["enrichment_run_ids"], ["enrich_001"])
        self.assertEqual(manifest["records_matched_openalex"], 1)
        self.assertEqual(manifest["records_with_author_h_index"], 1)
        self.assertEqual(manifest["records_with_sjr_quartile"], 1)

    def test_rejects_non_ingestion_schema(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "references.csv"
            pd.DataFrame([{"Title": "Legacy record"}]).to_csv(path, index=False)
            with self.assertRaisesRegex(ValueError, "faltan columnas"):
                load_analysis_corpus(path)

    def test_selects_included_records_by_canonical_id(self):
        with tempfile.TemporaryDirectory() as directory:
            frame, _ = load_analysis_corpus(self.make_corpus(directory))
            ledger = Path(directory) / "primary_studies.csv"
            pd.DataFrame([{"canonical_id": "ref_001"}]).to_csv(ledger, index=False)
            selected, manifest = select_included_records(frame, ledger)

        self.assertEqual(list(selected["canonical_id"]), ["ref_001"])
        self.assertEqual(manifest["included_records"], 1)

    def test_rejects_included_id_outside_master_corpus(self):
        with tempfile.TemporaryDirectory() as directory:
            frame, _ = load_analysis_corpus(self.make_corpus(directory))
            ledger = Path(directory) / "primary_studies.csv"
            pd.DataFrame([{"canonical_id": "ref_missing"}]).to_csv(ledger, index=False)
            with self.assertRaisesRegex(ValueError, "ausentes del corpus maestro"):
                select_included_records(frame, ledger)


if __name__ == "__main__":
    unittest.main()
