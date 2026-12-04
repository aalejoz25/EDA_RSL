import unittest

from retrieve_open_databases_full_text import exact_title


class OpenDatabasesRetrievalTests(unittest.TestCase):
    def test_accepts_exact_normalized_title(self):
        self.assertTrue(exact_title("Calidad del Mangó: IA", "Calidad del mango - IA"))

    def test_rejects_partial_title(self):
        self.assertFalse(exact_title("Calidad del mango", "Calidad del mango mediante IA"))


if __name__ == "__main__":
    unittest.main()
