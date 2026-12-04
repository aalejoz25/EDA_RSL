import unittest

from retrieve_core_full_text import candidate_urls, core_title_query, exact_match


class CoreRetrievalTests(unittest.TestCase):
    def test_accepts_exact_doi_or_normalized_title(self):
        row = {"doi": "10.1234/ABC", "title": "Calidad del Mangó: IA"}
        self.assertTrue(exact_match(row, {"doi": "10.1234/abc", "title": "Different"}))
        self.assertTrue(exact_match(row, {"doi": "", "title": "Calidad del mango - IA"}))

    def test_rejects_partial_title(self):
        row = {"doi": "", "title": "Calidad del mango"}
        self.assertFalse(exact_match(row, {"doi": "", "title": "Calidad del mango mediante IA"}))

    def test_uses_primary_title_and_escapes_core_query_syntax(self):
        query = core_title_query("ArecaSafe: Crop/Health; [Título traducido]")
        self.assertEqual(query, 'title:"ArecaSafe\\: Crop\\/Health"')

    def test_collects_unique_https_full_text_urls(self):
        work = {
            "downloadUrl": "https://core.ac.uk/download/1.pdf",
            "sourceFulltextUrls": [
                "https://core.ac.uk/download/1.pdf", "http://example.org/paper.pdf",
                "https://repository.example/paper.pdf",
            ],
        }
        self.assertEqual(candidate_urls(work), [
            "https://core.ac.uk/download/1.pdf", "https://repository.example/paper.pdf",
        ])


if __name__ == "__main__":
    unittest.main()
