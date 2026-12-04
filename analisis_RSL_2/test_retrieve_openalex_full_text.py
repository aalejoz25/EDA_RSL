import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from retrieve_openalex_full_text import retrieve_one, valid_pdf


class FakeResponse:
    def __init__(self, content: bytes, content_type: str):
        self.content = content
        self.status_code = 200
        self.headers = {"Content-Type": content_type}
        self.url = "https://repository.example.org/file.pdf"

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def iter_content(self, chunk_size: int):
        yield self.content


class RetrieveOpenAlexTests(unittest.TestCase):
    def setUp(self):
        self.row = {
            "canonical_id": "ref_1234",
            "doi": "10.1000/example",
            "title": "Example study",
            "candidate_url": "https://repository.example.org/file.pdf",
            "candidate_url_source": "openalex_best_oa_location",
            "candidate_license": "cc-by",
            "candidate_version": "publishedVersion",
        }

    def test_rejects_html_even_when_url_ends_in_pdf(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            (output / "pdfs").mkdir()
            with patch("retrieve_openalex_full_text.preexisting_pdf", return_value=""), patch(
                "retrieve_openalex_full_text.requests.get",
                return_value=FakeResponse(b"<html>Access denied</html>", "text/html"),
            ):
                result = retrieve_one(self.row, output, 5)
            self.assertEqual(result["status"], "not_pdf")
            self.assertFalse(list((output / "pdfs").iterdir()))

    def test_preserves_valid_pdf_for_later_bibliographic_review(self):
        pdf = b"%PDF-1.7\n" + b"x" * 1024 + b"\n%%EOF\n"
        self.assertTrue(valid_pdf(pdf))
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            (output / "pdfs").mkdir()
            with patch("retrieve_openalex_full_text.ROOT", output), patch(
                "retrieve_openalex_full_text.preexisting_pdf", return_value=""
            ), patch("retrieve_openalex_full_text.requests.get", return_value=FakeResponse(pdf, "application/pdf")):
                result = retrieve_one(self.row, output, 5)
            self.assertEqual(result["status"], "retrieved_pending_bibliographic_validation")
            self.assertEqual((output / "pdfs" / "ref_1234.pdf").read_bytes(), pdf)

    def test_reviewed_replacement_ignores_existing_candidate(self):
        pdf = b"%PDF-1.7\n" + b"x" * 1024 + b"\n%%EOF\n"
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            (output / "pdfs").mkdir()
            with patch("retrieve_openalex_full_text.ROOT", output), patch(
                "retrieve_openalex_full_text.preexisting_pdf", return_value="previous.pdf"
            ) as existing, patch(
                "retrieve_openalex_full_text.requests.get",
                return_value=FakeResponse(pdf, "application/pdf"),
            ):
                result = retrieve_one(self.row, output, 5, ignore_existing=True)
            existing.assert_not_called()
            self.assertEqual(result["status"], "retrieved_pending_bibliographic_validation")
            self.assertEqual((output / "pdfs" / "ref_1234.pdf").read_bytes(), pdf)


if __name__ == "__main__":
    unittest.main()
