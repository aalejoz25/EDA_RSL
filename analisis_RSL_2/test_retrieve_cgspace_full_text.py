import unittest

from retrieve_cgspace_full_text import match_record, metadata_values


class CgspaceRetrievalTests(unittest.TestCase):
    def test_maps_dspace_metadata_for_exact_matching(self):
        item = {
            "name": "Fallback",
            "metadata": {
                "dc.title": [{"value": "Exact title"}],
                "cg.identifier.doi": [{"value": "10.1234/example"}],
            },
        }
        self.assertEqual(metadata_values(item, "dc.title"), ["Exact title"])
        self.assertEqual(match_record(item), {"title": "Exact title", "doi": "10.1234/example"})


if __name__ == "__main__":
    unittest.main()
