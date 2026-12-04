import unittest

from retrieve_arxiv_full_text import entries, pdf_url


class ArxivRetrievalTests(unittest.TestCase):
    def test_parses_title_doi_and_secure_pdf_url(self):
        payload = b'''<feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom">
        <entry><title>Example Paper</title><arxiv:doi>10.1234/example</arxiv:doi>
        <link title="pdf" href="http://arxiv.org/pdf/1234.5678" rel="related" type="application/pdf"/></entry></feed>'''
        record = entries(payload)[0]
        self.assertEqual(record["doi"], "10.1234/example")
        self.assertEqual(pdf_url(record), "https://arxiv.org/pdf/1234.5678")


if __name__ == "__main__":
    unittest.main()
