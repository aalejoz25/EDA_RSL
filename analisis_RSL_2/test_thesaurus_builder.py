import unittest
from pathlib import Path

from render_tesauros import execute_and_render
from thesaurus_builder import (
    AllOf,
    AnyOf,
    BlockRef,
    block_references,
    build_project_strategy,
    build_refined_candidate_strategy,
    build_single_query_candidate_strategy,
    build_targeted_single_query_candidate_strategy,
    count_boolean_operators,
    missing_required_facets,
    profile_for_database,
    render_strategy,
    write_generated_docs,
)


class ProjectSearchStrategyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.strategy = build_project_strategy()

    def test_defines_one_expression_with_all_required_groups(self):
        self.assertEqual({"T", "M", "D", "P", "S", "Q", "Y", "H"}, block_references(self.strategy.expression))
        self.assertEqual(set(), missing_required_facets(block_references(self.strategy.expression)))
        for profile in self.strategy.profiles.values():
            for subquery in profile.subqueries:
                self.assertEqual(set(), missing_required_facets(set(subquery.facet_keys)))

    def test_assigns_one_profile_per_database(self):
        expected = {
            "scopus": "expanded",
            "wos": "expanded",
            "ieee": "standard",
            "sciencedirect": "core",
        }
        for database, profile in expected.items():
            self.assertEqual(profile, profile_for_database(database, self.strategy).key)

    def test_disease_is_required_only_in_severity_branch(self):
        outcome = self.strategy.expression.items[-1]
        self.assertIsInstance(outcome, AnyOf)
        self.assertEqual(
            AllOf((BlockRef("D"), BlockRef("S"))),
            outcome.items[0],
        )
        self.assertEqual((BlockRef("Q"), BlockRef("Y")), outcome.items[1:])

    def test_every_database_uses_its_supported_field_syntax(self):
        self.assertTrue(render_strategy("scopus", self.strategy, "canonical").startswith("TITLE-ABS-KEY("))
        self.assertTrue(render_strategy("wos", self.strategy, "canonical").startswith("TS=("))
        ieee = render_strategy("ieee", self.strategy, "canonical")
        self.assertIn('"All Metadata":', ieee)
        self.assertNotIn("*", ieee)
        science_direct = render_strategy("sciencedirect", self.strategy, "canonical")
        self.assertNotIn("TITLE-ABS-KEY", science_direct)
        self.assertNotIn("TS=", science_direct)
        self.assertNotIn("*", science_direct)

    def test_compact_blocks_use_controlled_wildcards(self):
        expected = {
            "T": "artificial intellig*",
            "M": "hyperspectral*",
            "D": "diseas*",
            "P": "predict*",
            "S": "sever*",
            "Q": "soluble solid*",
            "Y": "yield predic*",
            "H": "horticultur*",
        }
        for key, wildcard in expected.items():
            self.assertIn(wildcard, str(self.strategy.blocks[key].expression))

    def test_subqueries_remain_compact_by_platform(self):
        maximum_lengths = {"scopus": 2200, "wos": 2200, "ieee": 3000, "sciencedirect": 220}
        for database, maximum in maximum_lengths.items():
            for subquery in profile_for_database(database, self.strategy).subqueries:
                self.assertLessEqual(len(render_strategy(database, self.strategy, subquery.key)), maximum, database)

    def test_sciencedirect_respects_boolean_limit(self):
        profile = profile_for_database("sciencedirect", self.strategy)
        self.assertTrue(all(count_boolean_operators(item.expression) <= 8 for item in profile.subqueries))
        self.assertEqual(8, profile.max_boolean_operators)

    def test_search_does_not_enumerate_specific_algorithms(self):
        technology = str(self.strategy.blocks["T"].expression)
        for algorithm in ("XGBoost", "random forest", "support vector machine"):
            self.assertNotIn(algorithm, technology)

    def test_technology_covers_ai_ml_and_dl(self):
        technology = str(self.strategy.blocks["T"].expression)
        for family in ("artificial intellig*", "machine learn*", "deep learn*"):
            self.assertIn(family, technology)
        self.assertIn("artificial intelligence", render_strategy("ieee", self.strategy, "canonical"))
        self.assertIn("machine learning", render_strategy("sciencedirect", self.strategy, "canonical"))

    def test_quality_branch_covers_nutritional_composition(self):
        quality = str(self.strategy.blocks["Q"].expression)
        for concept in ("nutritional composition", "macronutrient content", "micronutrient content", "protein content", "vitamin content"):
            self.assertIn(concept, quality)

    def test_task_covers_target_and_precursor_actions(self):
        task = str(self.strategy.blocks["P"].expression)
        for action in ("predict*", "quantif*"):
            self.assertIn(action, task)
        for precursor in ("detect*", "count*"):
            self.assertNotIn(precursor, task)

    def test_generated_documentation_is_synchronized(self):
        output = Path(__file__).parent / "metodologia_busqueda" / "ecuaciones_generadas"
        self.assertEqual([], write_generated_docs(output, check=True))

    def test_notebook_consumes_canonical_strategy(self):
        notebook = (Path(__file__).parent / "tesauros.ipynb").read_text(encoding="utf-8")
        self.assertIn("build_project_strategy", notebook)
        self.assertIn("render_strategies", notebook)
        self.assertNotIn("render_family", notebook)
        self.assertNotIn("strategy.families", notebook)

    def test_protocol_is_autonomous_and_matches_canonical_logic(self):
        protocol = (Path(__file__).parent / "metodologia_busqueda" / "01_alcance_y_preguntas.md").read_text(encoding="utf-8")
        self.assertNotIn("anteproyecto", protocol.casefold())
        self.assertIn("T AND M AND P AND H AND ((D AND S) OR Q OR Y)", protocol)
        for question in ("RQ1", "RQ2", "RQ3", "RQ4", "RQ5"):
            self.assertIn(question, protocol)

    def test_exported_markdown_matches_executed_notebook(self):
        expected = execute_and_render()
        exported = (Path(__file__).parent / "metodologia_busqueda" / "tesauros_ejecutado.md").read_text(encoding="utf-8")
        self.assertEqual(expected, exported)


class RefinedCandidateStrategyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.strategy = build_refined_candidate_strategy()

    def test_preserves_rq1_conceptual_logic(self):
        self.assertEqual(
            {"T", "M", "D", "P", "S", "Q", "Y", "H"},
            block_references(self.strategy.expression),
        )
        self.assertEqual("2.0-candidate", self.strategy.version)

    def test_refines_imaging_with_thesaurus_terms_and_context(self):
        modality = str(self.strategy.blocks["M"].expression)
        for value in (
            "image analys*", "image process*", "computer vision", "machine vision",
            "hyperspectral*", "multispectral*", "spectroscop*",
        ):
            self.assertIn(value, modality)
        self.assertIn("Near(left=SearchTerm(value='imag*'", modality)

    def test_uses_supported_proximity_syntax(self):
        scopus = render_strategy("scopus", self.strategy, "canonical")
        wos = render_strategy("wos", self.strategy, "canonical")
        self.assertIn("imag* W/3", scopus)
        self.assertIn("imag* NEAR/3", wos)
        self.assertIn("DOCTYPE(ar)", scopus)
        self.assertIn("DT=(Article OR Proceedings Paper)", wos)

    def test_sciencedirect_preserves_each_outcome_branch(self):
        rendered = dict(
            (subquery.key, render_strategy("sciencedirect", self.strategy, subquery.key))
            for subquery in profile_for_database("sciencedirect", self.strategy).subqueries
        )
        self.assertIn('"disease severity"', rendered["severity"])
        self.assertIn('"internal quality"', rendered["quality-internal-brix"])
        self.assertIn('"nutritional composition"', rendered["quality-nutritional"])
        self.assertIn('"yield prediction"', rendered["yield"])
        self.assertNotIn(" OR quality OR nutrition OR yield", "\n".join(rendered.values()))

    def test_sciencedirect_subqueries_respect_boolean_limit(self):
        profile = profile_for_database("sciencedirect", self.strategy)
        self.assertEqual(9, len(profile.subqueries))
        self.assertTrue(
            all(count_boolean_operators(item.expression) <= 8 for item in profile.subqueries)
        )

    def test_candidate_documentation_is_synchronized(self):
        output = Path(__file__).parent / "metodologia_busqueda" / "ecuaciones_candidatas_v2.0"
        self.assertEqual([], write_generated_docs(output, check=True, strategy=self.strategy))


class SingleQueryCandidateStrategyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.strategy = build_single_query_candidate_strategy()

    def test_uses_one_query_per_database_without_document_type_filters(self):
        for database in ("scopus", "ieee", "wos", "sciencedirect"):
            profile = profile_for_database(database, self.strategy)
            self.assertEqual(1, len(profile.subqueries))
            query = render_strategy(database, self.strategy, "canonical")
            self.assertNotIn("DOCTYPE", query)
            self.assertNotIn("DT=", query)
        self.assertEqual({}, self.strategy.interface_limits)

    def test_sciencedirect_compact_query_respects_boolean_limit(self):
        profile = profile_for_database("sciencedirect", self.strategy)
        query = profile.subqueries[0]
        self.assertEqual(8, count_boolean_operators(query.expression))
        rendered = render_strategy("sciencedirect", self.strategy, "canonical")
        for value in ("machine learning", "imaging", "spectroscopy", "crop", "severity", "quality", "yield"):
            self.assertIn(value, rendered)

    def test_single_query_candidate_documentation_is_synchronized(self):
        output = Path(__file__).parent / "metodologia_busqueda" / "ecuaciones_candidatas_v2.1"
        self.assertEqual([], write_generated_docs(output, check=True, strategy=self.strategy))


class TargetedSingleQueryCandidateStrategyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.strategy = build_targeted_single_query_candidate_strategy()
        cls.previous = build_single_query_candidate_strategy()

    def test_uses_one_query_per_database_and_preserves_three_equations(self):
        self.assertEqual("2.2-candidate", self.strategy.version)
        for database in ("scopus", "ieee", "wos", "sciencedirect"):
            self.assertEqual(1, len(profile_for_database(database, self.strategy).subqueries))
        for database in ("scopus", "ieee", "wos"):
            self.assertEqual(
                render_strategy(database, self.previous, "canonical"),
                render_strategy(database, self.strategy, "canonical"),
            )

    def test_sciencedirect_query_is_specific_and_respects_boolean_limit(self):
        profile = profile_for_database("sciencedirect", self.strategy)
        self.assertEqual(8, count_boolean_operators(profile.subqueries[0].expression))
        self.assertEqual(
            '("machine learning" AND (imaging OR spectroscopy) AND '
            '(horticulture OR fruit OR vegetable) AND '
            '("disease severity" OR "internal quality" OR "yield prediction"))',
            render_strategy("sciencedirect", self.strategy, "canonical"),
        )

    def test_targeted_candidate_documentation_is_synchronized(self):
        output = Path(__file__).parent / "metodologia_busqueda" / "ecuaciones_candidatas_v2.2"
        self.assertEqual([], write_generated_docs(output, check=True, strategy=self.strategy))


if __name__ == "__main__":
    unittest.main()
