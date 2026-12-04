import unittest

from retrieve_institutional_sciencedirect_full_text import (
    base_record,
    is_chrome_pdf_viewer_frame,
    official_pdf_url,
    sciencedirect_pii,
)


class InstitutionalScienceDirectTests(unittest.TestCase):
    def test_extracts_pii_from_exported_pdf_url(self):
        self.assertEqual(
            sciencedirect_pii({"pdf_url": "https://www.sciencedirect.com/science/article/pii/S0169743921000551/pdf"}),
            "S0169743921000551",
        )

    def test_builds_institutional_pii_landing(self):
        row = {"canonical_id": "ref_1", "doi": "10.1016/example", "title": "Example",
               "sciencedirect_pii": "S123456789"}
        record = base_record(row)
        self.assertEqual(
            record["candidate_url"],
            "https://www-sciencedirect-com.bdigital.udistrital.edu.co/science/article/pii/S123456789",
        )

    def test_recognizes_chrome_pdf_viewer_frame(self):
        url = "chrome-extension://mhjfbmdgcfjbbpaeojofohoefgiehjai/index.html"
        self.assertTrue(is_chrome_pdf_viewer_frame(url))

    def test_rejects_non_viewer_frame(self):
        self.assertFalse(is_chrome_pdf_viewer_frame("https://pdf.sciencedirectassets.com/main.pdf"))

    def test_resolves_relative_official_pdf_url(self):
        self.assertEqual(
            official_pdf_url(
                "https://www-sciencedirect-com.bdigital.udistrital.edu.co/science/article/pii/S123",
                "/science/article/pii/S123/pdfft?pid=main.pdf",
            ),
            "https://www-sciencedirect-com.bdigital.udistrital.edu.co/science/article/pii/S123/pdfft?pid=main.pdf",
        )


if __name__ == "__main__":
    unittest.main()
