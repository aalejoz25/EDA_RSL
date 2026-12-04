import unittest

from retrieve_figshare_full_text import pdf_urls


class FigshareRetrievalTests(unittest.TestCase):
    def test_accepts_only_unique_https_pdf_files(self):
        article = {"files": [
            {"name": "paper.pdf", "download_url": "https://figshare.com/ndownloader/files/1"},
            {"name": "data.csv", "download_url": "https://figshare.com/ndownloader/files/2"},
            {"name": "copy.pdf", "download_url": "https://figshare.com/ndownloader/files/1"},
        ]}
        self.assertEqual(pdf_urls(article), ["https://figshare.com/ndownloader/files/1"])


if __name__ == "__main__":
    unittest.main()
