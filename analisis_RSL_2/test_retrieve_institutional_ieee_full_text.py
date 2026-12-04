import unittest

from retrieve_institutional_ieee_full_text import ieee_pdf_url, institutional_url


class InstitutionalIeeeRetrievalTests(unittest.TestCase):
    def test_rewrites_only_ieee_host_to_institutional_proxy(self):
        public = "https://ieeexplore.ieee.org/stamp/stamp.jsp?arnumber=123"
        self.assertEqual(
            institutional_url(public),
            "https://ieeexplore-ieee-org.bdigital.udistrital.edu.co/stamp/stamp.jsp?arnumber=123",
        )

    def test_rejects_non_ieee_url(self):
        with self.assertRaises(ValueError):
            institutional_url("https://example.org/file.pdf")

    def test_builds_stamp_url_from_exported_arnumber(self):
        self.assertEqual(
            ieee_pdf_url({"ieee_arnumber": "9861649", "doi": "10.1109/test"}),
            "https://ieeexplore.ieee.org/stamp/stamp.jsp?tp=&arnumber=9861649",
        )


if __name__ == "__main__":
    unittest.main()
