import unittest

from prepare_manual_full_text_queue import ris_record, routes


class ManualFullTextQueueTests(unittest.TestCase):
    def test_prioritizes_missing_doi(self):
        priority, suggested = routes("No DOI", "")
        self.assertEqual(priority, "1")
        self.assertIn("exact_title_search", suggested)

    def test_prioritizes_manual_ieee(self):
        priority, suggested = routes("IEEE Xplore", "10.1109/example")
        self.assertEqual(priority, "1")
        self.assertIn("manual_pdf_review", suggested)

    def test_writes_canonical_id_to_ris(self):
        text = ris_record({
            "canonical_id": "ref_1", "title": "Example", "authors": "A. Author; B. Author",
            "year": "2024", "source_title": "Journal", "doi": "10.1/example", "document_type": "Article",
        })
        self.assertIn("ID  - ref_1", text)
        self.assertIn("AU  - A. Author", text)
        self.assertIn("DO  - 10.1/example", text)


if __name__ == "__main__":
    unittest.main()
