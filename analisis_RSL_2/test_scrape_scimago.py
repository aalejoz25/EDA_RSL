import tempfile
import unittest
from pathlib import Path

import pandas as pd

from scrape_scimago import match_ranking, read_ranking


class ScimagoCollectorTests(unittest.TestCase):
    def test_reads_annual_ranking_and_matches_locally_by_issn(self):
        ranking = pd.DataFrame(
            [
                {
                    "Title": "Remote Sensing of Environment",
                    "Issn": "00344257, 18790870",
                    "SJR": "4,266",
                    "SJR Best Quartile": "Q1",
                    "H index": "410",
                }
            ]
        )
        journals = pd.DataFrame(
            [
                {
                    "openalex_source_id": "S1",
                    "display_name": "Remote Sensing of Environment",
                    "issn_l": "0034-4257",
                    "issns": "0034-4257; 1879-0870",
                },
                {
                    "openalex_source_id": "S2",
                    "display_name": "No ISSN",
                    "issn_l": "",
                    "issns": "",
                },
            ]
        )
        matched, ledger = match_ranking(journals, ranking, year=2025, retrieved_at="2026-09-16T00:00:00+00:00")
        self.assertEqual(len(matched), 1)
        self.assertEqual(matched.loc[0, "SJR"], "4,266")
        self.assertEqual(matched.loc[0, "SJR Best Quartile"], "Q1")
        self.assertEqual(matched.loc[0, "Matched ISSN"], "0034-4257")
        self.assertEqual(ledger.loc[1, "status"], "missing_issn")

    def test_reads_semicolon_delimited_scimago_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "ranking.csv"
            pd.DataFrame(
                [{"Title": "Journal", "Issn": "12345678", "SJR": "1,5", "SJR Best Quartile": "Q2"}]
            ).to_csv(path, sep=";", index=False)
            ranking = read_ranking(path)
        self.assertEqual(ranking.loc[0, "Title"], "Journal")
        self.assertEqual(ranking.loc[0, "SJR"], "1.5")
        self.assertIn("H index", ranking.columns)


if __name__ == "__main__":
    unittest.main()
