import unittest

from retrieve_crossref_full_text import crossref_pdf_url, publisher_pdf_fallback


class CrossrefRetrievalTests(unittest.TestCase):
    def test_selects_explicit_https_pdf_link(self):
        message = {"link": [
            {"URL": "https://example.org/article", "content-type": "text/html"},
            {"URL": "https://example.org/article/pdf", "content-type": "unspecified"},
        ]}
        self.assertEqual(crossref_pdf_url(message), "https://example.org/article/pdf")

    def test_rejects_non_pdf_and_insecure_links(self):
        message = {"link": [
            {"URL": "https://example.org/article", "content-type": "text/html"},
            {"URL": "http://example.org/article.pdf", "content-type": "application/pdf"},
        ]}
        self.assertEqual(crossref_pdf_url(message), "")

    def test_builds_springer_pdf_fallback(self):
        self.assertEqual(
            publisher_pdf_fallback("10.1007/s11694-024-02655-y"),
            "https://link.springer.com/content/pdf/10.1007/s11694-024-02655-y.pdf",
        )


if __name__ == "__main__":
    unittest.main()
