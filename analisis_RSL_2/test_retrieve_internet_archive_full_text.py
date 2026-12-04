import unittest

from retrieve_internet_archive_full_text import open_license, pdf_files


class InternetArchiveRetrievalTests(unittest.TestCase):
    def test_accepts_explicit_open_license(self):
        url = "https://creativecommons.org/licenses/by/4.0/"
        self.assertEqual(open_license(url), url)
        self.assertEqual(open_license("https://example.com/terms"), "")

    def test_accepts_only_original_pdf_files(self):
        metadata = {"files": [
            {"name": "paper.pdf", "format": "Text PDF", "source": "original"},
            {"name": "derived.pdf", "format": "Text PDF", "source": "derivative"},
            {"name": "data.csv", "format": "CSV", "source": "original"},
        ]}
        self.assertEqual(pdf_files(metadata), ["paper.pdf"])


if __name__ == "__main__":
    unittest.main()
