import unittest

from retrieve_lareferencia_full_text import (
    PdfLinkParser,
    legal_https,
    matching_record,
    normalized_title,
)


class LaReferenciaRetrievalTests(unittest.TestCase):
    def test_normalizes_title(self):
        self.assertEqual(normalized_title("Calidad del Mangó: IA"), "calidad del mango ia")

    def test_requires_exact_normalized_title(self):
        records = [{"title": "Calidad del mango: IA"}, {"title": "Another article"}]
        self.assertEqual(matching_record("Calidad del Mangó - IA", records), records[0])
        self.assertIsNone(matching_record("Calidad del mango", records))

    def test_extracts_repository_pdf_links(self):
        parser = PdfLinkParser()
        parser.feed('<meta name="citation_pdf_url" content="/paper.pdf"><a href="/other.pdf">PDF</a>')
        self.assertEqual(parser.links, ["/paper.pdf", "/other.pdf"])

    def test_rejects_unauthorized_hosts(self):
        self.assertTrue(legal_https("https://repository.example.edu/paper.pdf"))
        self.assertFalse(legal_https("https://sci-hub.example/paper.pdf"))


if __name__ == "__main__":
    unittest.main()
