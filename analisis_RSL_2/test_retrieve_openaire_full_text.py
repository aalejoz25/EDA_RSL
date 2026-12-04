import unittest

from retrieve_openaire_full_text import open_urls, record_doi, response_records


class OpenAireRetrievalTests(unittest.TestCase):
    def test_extracts_doi(self):
        record = {"pid": [{"@classid": "pmid", "$": "1"}, {"@classid": "doi", "$": "10.1/ABC"}]}
        self.assertEqual(record_doi(record), "10.1/abc")

    def test_keeps_only_open_non_doi_locations(self):
        record = {"children": {"instance": [
            {"accessright": {"@classid": "OPEN"}, "webresource": {"url": {"$": "https://repo.example/paper"}}},
            {"accessright": {"@classid": "OPEN"}, "webresource": {"url": {"$": "https://doi.org/10.1/a"}}},
            {"accessright": {"@classid": "CLOSED"}, "webresource": {"url": {"$": "https://closed.example/paper"}}},
        ]}}
        self.assertEqual(open_urls(record), ["https://repo.example/paper"])

    def test_unwraps_response_records(self):
        record = {"pid": {"@classid": "doi", "$": "10.1/a"}}
        payload = {"response": {"results": {"result": {"metadata": {"oaf:entity": {"oaf:result": record}}}}}}
        self.assertEqual(response_records(payload), [record])


if __name__ == "__main__":
    unittest.main()
