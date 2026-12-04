import unittest
from pathlib import Path

from consolidate_full_text_ledger import ROOT, rooted, state


class ConsolidatedFullTextLedgerTests(unittest.TestCase):
    def test_verified_document_is_ready(self):
        self.assertEqual(state({"best_validation_status": "verified", "attempt_count": "2", "audit_route": "doi_landing_only"}),
                         ("verified", "ready_for_elicit"))

    def test_unattempted_doi_remains_explicit(self):
        self.assertEqual(state({"best_validation_status": "", "attempt_count": "0", "audit_route": "doi_landing_only"}),
                         ("unattempted_doi", "resolve_doi_at_official_publisher"))

    def test_relative_cli_paths_are_rooted_at_project_directory(self):
        self.assertEqual(rooted(Path("full_text/example.csv")), ROOT / "full_text/example.csv")


if __name__ == "__main__":
    unittest.main()
