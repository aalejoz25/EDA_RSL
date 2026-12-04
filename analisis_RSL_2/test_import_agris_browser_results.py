import argparse
import unittest

from import_agris_browser_results import parse_exact


class AgrisBrowserImportTests(unittest.TestCase):
    def test_parses_exact_agris_record(self):
        value = "ref_123=https://agris.fao.org/search/en/records/abc"
        self.assertEqual(parse_exact(value), ("ref_123", "https://agris.fao.org/search/en/records/abc"))

    def test_rejects_non_agris_url(self):
        with self.assertRaises(argparse.ArgumentTypeError):
            parse_exact("ref_123=https://example.com/record")


if __name__ == "__main__":
    unittest.main()
