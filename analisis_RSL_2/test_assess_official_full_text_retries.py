import unittest

from assess_official_full_text_retries import classify


class AssessOfficialFullTextRetriesTests(unittest.TestCase):
    def test_open_license_has_highest_retry_priority(self):
        result = classify({"access_denied"}, {"openalex"}, True, True)
        self.assertEqual(result[:2], ("open_official_or_repository_retry", "1"))

    def test_institutional_network_error_is_transient_retry(self):
        result = classify({"network_error"}, {"ieee_institutional_proxy"}, False, True)
        self.assertEqual(result[:2], ("institutional_transient_retry", "1"))

    def test_doi_without_pdf_evidence_is_not_claimed_retrievable(self):
        result = classify({"crossref_no_pdf_link"}, {"crossref"}, False, True)
        self.assertEqual(result[:2], ("official_landing_no_pdf_identified", "3"))

    def test_record_without_doi_requires_source_identification(self):
        result = classify(set(), set(), False, False)
        self.assertEqual(result[:2], ("index_record_only_no_doi", "4"))


if __name__ == "__main__":
    unittest.main()
