import unittest

from retrieve_europe_pmc_full_text import pdf_url


class EuropePmcRetrievalTests(unittest.TestCase):
    def test_selects_explicit_open_access_pdf(self):
        result = {"isOpenAccess": "Y", "fullTextUrlList": {"fullTextUrl": [
            {"documentStyle": "pdf", "url": "https://europepmc.org/article.pdf"}
        ]}}
        self.assertEqual(pdf_url(result), "https://europepmc.org/article.pdf")

    def test_builds_pmc_pdf_url(self):
        self.assertEqual(
            pdf_url({"isOpenAccess": "Y", "pmcid": "PMC123"}),
            "https://europepmc.org/articles/PMC123?pdf=render",
        )

    def test_rejects_closed_result(self):
        self.assertEqual(pdf_url({"isOpenAccess": "N", "pmcid": "PMC123"}), "")


if __name__ == "__main__":
    unittest.main()
