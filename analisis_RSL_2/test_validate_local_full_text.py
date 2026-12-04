import unittest

from validate_local_full_text import classify, normalize, title_coverage


class ValidateLocalFullTextTests(unittest.TestCase):
    def test_normalization_removes_accents_and_punctuation(self):
        self.assertEqual(normalize("Predicción: Calidad—Interna"), "prediccion calidad interna")

    def test_title_coverage_ignores_short_tokens(self):
        self.assertEqual(title_coverage("AI for Apple Disease", "Apple disease detection"), 2 / 3)

    def test_exact_doi_and_title_match_are_verified(self):
        status, _ = classify(structurally_valid=True, pages=10, text_chars=5000,
                             doi_expected=True, doi_match=True, coverage=0.90,
                             year_match=True)
        self.assertEqual(status, "verified")

    def test_title_only_match_is_probable(self):
        status, _ = classify(structurally_valid=True, pages=8, text_chars=5000,
                             doi_expected=False, doi_match=False, coverage=0.95,
                             year_match=True)
        self.assertEqual(status, "probable")

    def test_exact_doi_and_year_with_unextractable_title_are_probable(self):
        status, _ = classify(structurally_valid=True, pages=6, text_chars=5000,
                             doi_expected=True, doi_match=True, coverage=0.10,
                             year_match=True)
        self.assertEqual(status, "probable")

    def test_exact_doi_without_year_or_title_requires_manual_review(self):
        status, _ = classify(structurally_valid=True, pages=6, text_chars=5000,
                             doi_expected=True, doi_match=True, coverage=0.10,
                             year_match=False)
        self.assertEqual(status, "manual_review")

    def test_html_renamed_as_pdf_is_invalid(self):
        status, _ = classify(structurally_valid=False, pages=0, text_chars=0,
                             doi_expected=True, doi_match=False, coverage=0,
                             year_match=False)
        self.assertEqual(status, "invalid")


if __name__ == "__main__":
    unittest.main()
