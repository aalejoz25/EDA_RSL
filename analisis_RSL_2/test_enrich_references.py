import tempfile
import unittest
from pathlib import Path

import pandas as pd

from enrich_references import (
    ApiResult,
    crossref_metadata,
    enrich_corpus,
    load_scimago,
    normalize_doi,
    normalize_issn,
    openalex_work_metadata,
)


class FakeClient:
    def __init__(self, responses):
        self.responses = responses
        self.calls = []

    def get(self, service, url, *, key, params=None):
        self.calls.append((service, key))
        payload = self.responses.get((service, key))
        status = "ok" if payload is not None else "not_found"
        return ApiResult(status, 200 if payload is not None else 404, payload, False, "2026-09-15T00:00:00+00:00")


class EnrichmentTests(unittest.TestCase):
    def test_normalizes_identifiers(self):
        self.assertEqual(normalize_doi("https://doi.org/10.1000/ABC."), "10.1000/abc")
        self.assertEqual(normalize_doi("not-a-doi"), "")
        self.assertEqual(normalize_issn("1234 567X"), "1234-567X")
        self.assertEqual(normalize_issn("123"), "")

    def test_extracts_crossref_and_openalex_metadata(self):
        crossref = crossref_metadata(
            {
                "message": {
                    "title": ["Title"],
                    "container-title": ["Journal"],
                    "ISSN": ["1234-567X"],
                    "published-online": {"date-parts": [[2026, 9, 1]]},
                }
            }
        )
        self.assertEqual(crossref["source_title"], "Journal")
        self.assertEqual(crossref["issns"], ["1234-567X"])
        self.assertEqual(crossref["published_online"], "2026-09-01")

        work = openalex_work_metadata(
            {
                "id": "https://openalex.org/W1",
                "cited_by_count": 8,
                "open_access": {"is_oa": True, "oa_status": "gold"},
                "primary_location": {
                    "source": {
                        "id": "https://openalex.org/S1",
                        "display_name": "Journal",
                        "issn_l": "1234-567X",
                        "issn": ["1234-567X"],
                    }
                },
                "authorships": [
                    {
                        "author": {
                            "id": "https://openalex.org/A1",
                            "display_name": "Ada Author",
                            "orcid": "https://orcid.org/0000-0000-0000-0001",
                        }
                    }
                ],
            }
        )
        self.assertEqual(work["source_id"], "S1")
        self.assertEqual(work["authors"][0]["openalex_author_id"], "A1")

    def test_loads_scimago_by_issn(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "scimago.csv"
            pd.DataFrame(
                [
                    {
                        "Title": "Journal",
                        "Issn": "1234-567X, 9876-5432",
                        "SJR": "2.1",
                        "SJR Best Quartile": "Q1",
                        "H index": "90",
                    },
                    {
                        "Title": "Journal without quartile",
                        "Issn": "1111-2222",
                        "SJR": "0.1",
                        "SJR Best Quartile": "-",
                        "H index": "2",
                    }
                ]
            ).to_csv(path, sep=";", index=False)
            data = load_scimago(path, 2024)

        self.assertEqual(data["1234-567X"]["quartile"], "Q1")
        self.assertEqual(data["9876-5432"]["year"], 2024)
        self.assertEqual(data["1111-2222"]["quartile"], "")

    def test_enriches_without_changing_canonical_population(self):
        crossref_payload = {
            "message": {
                "title": ["Crop quality"],
                "container-title": ["Journal"],
                "ISSN": ["1234-567X"],
            }
        }
        work_payload = {
            "id": "https://openalex.org/W1",
            "cited_by_count": 7,
            "open_access": {"is_oa": True, "oa_status": "gold"},
            "primary_location": {
                "source": {
                    "id": "https://openalex.org/S1",
                    "display_name": "Journal",
                    "issn_l": "1234-567X",
                    "issn": ["1234-567X"],
                }
            },
            "authorships": [
                {"author": {"id": "https://openalex.org/A1", "display_name": "Ada Author"}}
            ],
        }
        author_payload = {
            "id": "https://openalex.org/A1",
            "display_name": "Ada Author",
            "summary_stats": {"h_index": 12},
            "works_count": 20,
            "cited_by_count": 100,
        }
        source_payload = {
            "id": "https://openalex.org/S1",
            "display_name": "Journal",
            "type": "journal",
            "issn_l": "1234-567X",
            "issn": ["1234-567X"],
            "summary_stats": {"h_index": 80},
            "works_count": 1000,
            "cited_by_count": 5000,
        }
        client = FakeClient(
            {
                ("crossref", "work:10.1000/example"): crossref_payload,
                ("openalex", "work:10.1000/example"): work_payload,
                ("openalex", "author:A1"): author_payload,
                ("openalex", "source:S1"): source_payload,
            }
        )
        scimago = {
            "1234-567X": {
                "title": "Journal",
                "issn": "1234-567X",
                "sjr": "2.1",
                "quartile": "Q1",
                "h_index": "90",
                "year": 2024,
            }
        }

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            input_path = root / "unique_records.csv"
            pd.DataFrame(
                [
                    {
                        "canonical_id": "ref_1",
                        "title": "Crop quality",
                        "doi": "10.1000/example",
                        "source_title": "Journal",
                        "issn": "1234-567X",
                        "eissn": "",
                    },
                    {
                        "canonical_id": "ref_2",
                        "title": "No DOI",
                        "doi": "",
                        "source_title": "Conference",
                        "issn": "",
                        "eissn": "",
                    },
                ]
            ).to_csv(input_path, index=False)
            output_dir = root / "run"
            manifest = enrich_corpus(
                input_path,
                output_dir,
                run_id="test_run",
                client=client,
                scimago=scimago,
                scimago_year=2024,
            )
            enriched = pd.read_csv(output_dir / "enriched_records.csv", dtype=str, keep_default_na=False)
            authors = pd.read_csv(output_dir / "author_metrics.csv")

        self.assertEqual(list(enriched["canonical_id"]), ["ref_1", "ref_2"])
        self.assertEqual(enriched.loc[0, "author_h_index_max"], "12")
        self.assertEqual(enriched.loc[0, "journal_sjr_best_quartile"], "Q1")
        self.assertEqual(enriched.loc[1, "openalex_status"], "not_queried_missing_doi")
        self.assertEqual(authors.loc[0, "h_index"], 12)
        self.assertEqual(manifest["records"], 2)
        self.assertTrue(manifest["canonical_ids_unique"])


if __name__ == "__main__":
    unittest.main()
