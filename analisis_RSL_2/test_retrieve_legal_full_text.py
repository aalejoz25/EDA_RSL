import unittest

from retrieve_legal_full_text import selected_stages, stage_catalog


class RetrieveLegalFullTextTests(unittest.TestCase):
    def test_catalog_marks_credentialed_sources(self):
        catalog = stage_catalog(30, 2)
        self.assertEqual(catalog["unpaywall"].required_environment, "UNPAYWALL_EMAIL")
        self.assertEqual(catalog["core"].required_environment, "CORE_API_KEY")

    def test_selection_preserves_requested_order(self):
        stages = selected_stages("europe_pmc,openalex", 30, 2)
        self.assertEqual([stage.name for stage in stages], ["europe_pmc", "openalex"])

    def test_unknown_stage_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unknown legal retrieval stage"):
            selected_stages("openalex,scihub", 30, 2)

    def test_duplicate_stage_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "must be unique"):
            selected_stages("openalex,openalex", 30, 2)


if __name__ == "__main__":
    unittest.main()
