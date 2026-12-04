import unittest

from retrieve_openalex_missing_by_doi import legal_oa_location, normalize_doi


class OpenAlexMissingByDoiTests(unittest.TestCase):
    def test_normalizes_doi_url(self):
        self.assertEqual(normalize_doi("https://doi.org/10.1000/ABC"), "10.1000/abc")

    def test_selects_legal_open_access_pdf(self):
        work = {"best_oa_location": {"is_oa": True, "pdf_url": "https://repo.example/paper.pdf"}}
        self.assertEqual(legal_oa_location(work)["pdf_url"], "https://repo.example/paper.pdf")

    def test_rejects_unauthorized_host(self):
        work = {"best_oa_location": {"is_oa": True, "pdf_url": "https://sci-hub.example/paper.pdf"}}
        self.assertEqual(legal_oa_location(work), {})


if __name__ == "__main__":
    unittest.main()
