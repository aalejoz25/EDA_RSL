import unittest

from retrieve_semantic_scholar_full_text import legal_oa_url


class SemanticScholarRetrievalTests(unittest.TestCase):
    def test_accepts_https_url_marked_open_access(self):
        paper = {"isOpenAccess": True, "openAccessPdf": {"url": "https://repository.example/paper.pdf"}}
        self.assertEqual(legal_oa_url(paper), "https://repository.example/paper.pdf")

    def test_rejects_non_oa_and_unauthorized_hosts(self):
        self.assertEqual(legal_oa_url({"isOpenAccess": False, "openAccessPdf": {"url": "https://example/p.pdf"}}), "")
        self.assertEqual(legal_oa_url({"isOpenAccess": True, "openAccessPdf": {"url": "https://sci-hub.example/p.pdf"}}), "")


if __name__ == "__main__":
    unittest.main()
