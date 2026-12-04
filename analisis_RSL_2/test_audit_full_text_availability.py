import csv
import json
import tempfile
import unittest
from pathlib import Path

from audit_full_text_availability import audit_records, normalize_doi, write_outputs


class FullTextAvailabilityAuditTests(unittest.TestCase):
    def make_input(self, directory: Path) -> Path:
        path = directory / "enriched_records.csv"
        rows = [
            {
                "canonical_id": "ref_oa",
                "title": "Open article",
                "year": "2025",
                "doi": "https://doi.org/10.1000/OA",
                "url": "",
                "pdf_url": "",
                "openalex_work_id": "W1",
                "primary_source": "Scopus",
                "sources": "Scopus",
            },
            {
                "canonical_id": "ref_doi",
                "title": "Closed article",
                "year": "2024",
                "doi": "10.1000/closed",
                "url": "",
                "pdf_url": "",
                "openalex_work_id": "",
                "primary_source": "Web of Science",
                "sources": "Web of Science",
            },
        ]
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=rows[0])
            writer.writeheader()
            writer.writerows(rows)
        return path

    def make_cache(self, directory: Path) -> Path:
        cache = directory / "openalex"
        cache.mkdir()
        payload = {
            "status": "ok",
            "payload": {
                "id": "https://openalex.org/W1",
                "doi": "https://doi.org/10.1000/oa",
                "authorships": [],
                "open_access": {"is_oa": True, "oa_status": "gold"},
                "best_oa_location": {
                    "pdf_url": "https://example.org/article.pdf",
                    "landing_page_url": "https://example.org/article",
                    "license": "cc-by",
                    "version": "publishedVersion",
                },
                "locations": [],
            },
        }
        (cache / "work.json").write_text(json.dumps(payload), encoding="utf-8")
        return cache

    def test_normalizes_doi(self):
        self.assertEqual(normalize_doi("https://doi.org/10.1000/Example."), "10.1000/example")

    def test_audits_cached_pdf_and_doi_fallback(self):
        with tempfile.TemporaryDirectory() as name:
            directory = Path(name)
            audited, summary = audit_records(
                self.make_input(directory), self.make_cache(directory)
            )

        self.assertEqual(audited[0]["audit_route"], "openalex_best_pdf")
        self.assertEqual(audited[0]["candidate_license"], "cc-by")
        self.assertEqual(audited[1]["audit_route"], "doi_landing_only")
        self.assertEqual(summary["records"], 2)
        self.assertEqual(summary["direct_pdf_link_candidates"], 1)

    def test_writes_versioned_outputs(self):
        with tempfile.TemporaryDirectory() as name:
            directory = Path(name)
            audited, summary = audit_records(
                self.make_input(directory), self.make_cache(directory)
            )
            output = directory / "audit"
            write_outputs(output, audited, summary)

            self.assertTrue((output / "full_text_availability_audit.csv").is_file())
            self.assertTrue((output / "summary.json").is_file())
            self.assertTrue((output / "README.md").is_file())

    def test_refuses_to_overwrite_audit_directory(self):
        with tempfile.TemporaryDirectory() as name:
            directory = Path(name)
            audited, summary = audit_records(
                self.make_input(directory), self.make_cache(directory)
            )
            output = directory / "audit"
            output.mkdir()
            with self.assertRaises(FileExistsError):
                write_outputs(output, audited, summary)


if __name__ == "__main__":
    unittest.main()
