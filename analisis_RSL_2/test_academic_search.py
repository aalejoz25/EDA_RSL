import tempfile
import unittest
from pathlib import Path

from argparse import Namespace

from academic_search import (
    SearchRun,
    append_log,
    build_parser,
    detect_access_block,
    detect_execution_error,
    extract_result_count,
    load_configs,
    read_query,
    resolve_query,
    resolve_queries,
)


class AcademicSearchTests(unittest.TestCase):
    def test_loads_all_database_configs(self):
        config_file = Path(__file__).parent / "search_automation" / "databases.json"
        if not config_file.is_file():
            self.skipTest("Requiere la configuración local de las bases académicas")
        configs = load_configs(config_file)
        self.assertEqual({"scopus", "ieee", "wos", "sciencedirect"}, set(configs))

    def test_read_query_requires_exactly_one_source(self):
        with self.assertRaises(ValueError):
            read_query(None, None)
        with self.assertRaises(ValueError):
            read_query("query", Path("query.txt"))

    def test_extract_result_count_normalizes_separators(self):
        count = extract_result_count("1,234 document results", [r"(?P<count>[0-9,. ]+) document results"])
        self.assertEqual("1234", count)

    def test_extract_result_count_recognizes_no_results(self):
        self.assertEqual("0", extract_result_count("No results found.", [r"(?P<count>\d+) results"]))
        self.assertEqual("0", extract_result_count("No results foundfor query", []))
        self.assertEqual("0", extract_result_count("No documents matching your keywords were found", []))

    def test_detect_access_block_recognizes_human_verification(self):
        text = "There is unusual activity coming from your institution. Please verify you are human."
        self.assertEqual("There is unusual activity coming from your institution", detect_access_block(text))

    def test_detect_access_block_recognizes_microsoft_sso_redirect(self):
        self.assertEqual(
            "Microsoft SSO authentication required",
            detect_access_block("", "https://login.microsoftonline.com/tenant/saml2"),
        )

    def test_detect_execution_error_recognizes_platform_failure(self):
        self.assertEqual("Server.unexpectedError", detect_execution_error("Query Builder\nServer.unexpectedError"))

    def test_append_log_writes_one_header(self):
        run = SearchRun("id", "Scopus", "Scopus", "2026-08-13T00:00:00+00:00", "query", "")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "search_log.csv"
            append_log(path, run)
            append_log(path, run)
            lines = path.read_text(encoding="utf-8").splitlines()
        self.assertEqual(3, len(lines))
        self.assertEqual(1, sum(line.startswith("search_run_id,") for line in lines))

    def test_resolve_query_uses_canonical_equation(self):
        args = Namespace(database="scopus", canonical=True, query=None, query_file=None)
        query, family, subquery, version = resolve_query(args)
        self.assertTrue(query.startswith("TITLE-ABS-KEY("))
        self.assertEqual(("", "", "1.9"), (family, subquery, version))

    def test_each_database_resolves_one_canonical_query(self):
        common = dict(canonical=True, query=None, query_file=None)
        for database in ("scopus", "ieee", "wos", "sciencedirect"):
            resolved = resolve_queries(Namespace(database=database, **common))
            self.assertEqual(1, len(resolved))
            self.assertEqual("", resolved[0][2])

    def test_resolves_and_tracks_candidate_subqueries(self):
        args = Namespace(
            database="sciencedirect",
            canonical=True,
            query=None,
            query_file=None,
            strategy="v2.0-candidate",
            subquery="yield",
        )
        resolved = resolve_queries(args)
        self.assertEqual(1, len(resolved))
        query, family, subquery, version = resolved[0]
        self.assertIn('"yield prediction"', query)
        self.assertEqual(("refined-core", "yield", "2.0-candidate"), (family, subquery, version))

    def test_candidate_sciencedirect_exposes_nine_subqueries(self):
        args = Namespace(
            database="sciencedirect",
            canonical=True,
            query=None,
            query_file=None,
            strategy="v2.0-candidate",
            subquery=None,
        )
        self.assertEqual(9, len(resolve_queries(args)))

    def test_single_query_candidate_resolves_once_per_database(self):
        common = dict(
            canonical=True,
            query=None,
            query_file=None,
            strategy="v2.1-candidate",
            subquery=None,
        )
        for database in ("scopus", "ieee", "wos", "sciencedirect"):
            resolved = resolve_queries(Namespace(database=database, **common))
            self.assertEqual(1, len(resolved))
            self.assertEqual(("canonical", "2.1-candidate"), (resolved[0][2], resolved[0][3]))

    def test_targeted_candidate_resolves_once_per_database(self):
        common = dict(
            canonical=True,
            query=None,
            query_file=None,
            strategy="v2.2-candidate",
            subquery=None,
        )
        for database in ("scopus", "ieee", "wos", "sciencedirect"):
            resolved = resolve_queries(Namespace(database=database, **common))
            self.assertEqual(1, len(resolved))
            self.assertEqual(("canonical", "2.2-candidate"), (resolved[0][2], resolved[0][3]))
        self.assertEqual(
            '("machine learning" AND (imaging OR spectroscopy) AND '
            '(horticulture OR fruit OR vegetable) AND '
            '("disease severity" OR "internal quality" OR "yield prediction"))',
            resolve_queries(Namespace(database="sciencedirect", **common))[0][0],
        )

    def test_parser_accepts_targeted_candidate(self):
        args = build_parser().parse_args(
            [
                "sciencedirect",
                "--canonical",
                "--strategy",
                "v2.2-candidate",
                "--auto-export-format",
                "RIS",
            ]
        )
        self.assertEqual("v2.2-candidate", args.strategy)
        self.assertEqual("RIS", args.auto_export_format)

    def test_interactive_runs_allow_manual_verification(self):
        args = build_parser().parse_args(["wos", "--canonical", "--wait-for-login"])
        self.assertEqual(600_000, args.verification_timeout)
        self.assertEqual("chromium", args.browser_channel)
        self.assertFalse(args.system_browser)
        self.assertIsNone(args.record_manual_count)
        self.assertEqual(180_000, args.results_timeout)
        self.assertEqual(1_200_000, args.export_timeout)


if __name__ == "__main__":
    unittest.main()
