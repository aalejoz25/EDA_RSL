import unittest

from prepare_elicit_metadata_screening import clean_ris, ris_record
from retry_assessed_full_text import candidates


class ElicitMetadataScreeningTests(unittest.TestCase):
    def test_clean_ris_collapses_multiline_text(self):
        self.assertEqual(clean_ris("one\n two\r\nthree"), "one two three")

    def test_ris_contains_title_authors_abstract_and_canonical_id(self):
        value = ris_record({
            "canonical_id": "ref_1", "title": "A title", "authors": "One, A.; Two, B.",
            "abstract": "An abstract", "year": "2025", "source_title": "Journal",
            "doi": "10.1/test", "document_type": "Article",
        })
        self.assertIn("TI  - A title", value)
        self.assertEqual(value.count("AU  - "), 2)
        self.assertIn("AB  - An abstract", value)
        self.assertIn("N1  - canonical_id: ref_1", value)

    def test_retry_candidates_are_priority_one_https_only(self):
        row = {
            "priority": "1", "candidate_urls": "http://old; https://example.org/a.pdf",
            "canonical_id": "ref_1",
        }
        self.assertEqual([item["candidate_url"] for item in candidates(row)],
                         ["https://example.org/a.pdf"])

    def test_retry_candidates_skip_lower_priority(self):
        self.assertEqual(candidates({"priority": "2", "candidate_urls": "https://x.test"}), [])


if __name__ == "__main__":
    unittest.main()
