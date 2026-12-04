import unittest

from retrieve_unpaywall_full_text import oa_locations


class UnpaywallRetrievalTests(unittest.TestCase):
    def test_rejects_locations_when_record_is_closed(self):
        self.assertEqual(oa_locations({"is_oa": False, "oa_locations": [{"url": "https://repo.test/a"}]}), [])

    def test_deduplicates_and_prioritizes_pdf_url(self):
        location = {
            "url_for_pdf": "https://repo.test/a.pdf", "url": "https://repo.test/item",
            "license": "cc-by", "version": "acceptedVersion", "host_type": "repository",
        }
        locations = oa_locations({"is_oa": True, "best_oa_location": location, "oa_locations": [location]})
        self.assertEqual([item["url"] for item in locations], [
            "https://repo.test/a.pdf", "https://repo.test/item",
        ])
        self.assertEqual(locations[0]["license"], "cc-by")

    def test_rejects_unauthorized_location(self):
        locations = oa_locations({
            "is_oa": True,
            "oa_locations": [{"url_for_pdf": "https://sci-hub.example/a.pdf"}],
        })
        self.assertEqual(locations, [])


if __name__ == "__main__":
    unittest.main()
