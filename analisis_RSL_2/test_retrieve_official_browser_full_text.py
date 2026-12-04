import csv
import tempfile
import unittest
from pathlib import Path

from retrieve_official_browser_full_text import (
    candidates,
    is_chrome_pdf_viewer_frame,
    replace_host,
    retrieve,
)
from retrieve_openalex_full_text import valid_pdf


class OfficialBrowserRetrievalTests(unittest.TestCase):
    def test_replaces_public_host_with_institutional_proxy(self):
        self.assertEqual(
            replace_host("https://link.springer.com/content/pdf/example.pdf", "link-springer-com.proxy.test"),
            "https://link-springer-com.proxy.test/content/pdf/example.pdf",
        )

    def test_recognizes_chrome_pdf_viewer_frame(self):
        self.assertTrue(is_chrome_pdf_viewer_frame(
            "chrome-extension://mhjfbmdgcfjbbpaeojofohoefgiehjai/index.html"
        ))

    def test_candidates_exclude_usable_existing_pdf(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            log = root / "log.csv"
            validation = root / "validation.csv"
            with log.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, ["canonical_id", "candidate_url", "status"])
                writer.writeheader()
                writer.writerows([
                    {"canonical_id": "ref_existing", "candidate_url": "https://publisher.test/a.pdf", "status": "access_denied"},
                    {"canonical_id": "ref_missing", "candidate_url": "https://publisher.test/b.pdf", "status": "access_denied"},
                    {"canonical_id": "ref_other", "candidate_url": "https://other.test/c.pdf", "status": "access_denied"},
                ])
            with validation.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, ["canonical_id", "validation_status"])
                writer.writeheader()
                writer.writerow({"canonical_id": "ref_existing", "validation_status": "verified"})
            rows = candidates(log, "publisher.test", validation, {"access_denied"})
            self.assertEqual([row["canonical_id"] for row in rows], ["ref_missing"])

    def test_retrieve_preserves_valid_partial_download(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            (output / "pdfs").mkdir()
            data = b"%PDF-1.7\n" + b"x" * 1024 + b"\n%%EOF\n"
            target = output / "pdfs" / "ref_partial.pdf"
            target.write_bytes(data)
            row = {
                "canonical_id": "ref_partial", "doi": "10.1000/example",
                "title": "Example", "candidate_url": "https://publisher.test/a.pdf",
                "license": "cc-by", "version": "publishedVersion",
            }
            import retrieve_official_browser_full_text as module
            original_root = module.ROOT
            module.ROOT = output
            try:
                result = retrieve(None, row, output, 1000)
            finally:
                module.ROOT = original_root
            self.assertTrue(valid_pdf(target.read_bytes()))
            self.assertEqual(result["status"], "retrieved_pending_bibliographic_validation")


if __name__ == "__main__":
    unittest.main()
