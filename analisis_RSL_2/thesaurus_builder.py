"""Estrategia canónica y renderizadores de ecuaciones para la RSL.

`build_project_strategy` define el flujo vigente. Las clases `ThesaurusTerm` y
`ThesaurusBuilder` ofrecen una API genérica para explorar relaciones de tesauro,
pero no alimentan las ecuaciones canónicas ni la documentación generada.
"""

import argparse
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Dict, List, Set, Optional

class RelationType(Enum):
    BT = "BT"  # Broader Term
    NT = "NT"  # Narrower Term
    RT = "RT"  # Related Term
    UF = "UF"  # Used For
    USE = "USE"  # Use

class ThesaurusTerm:
    def __init__(self,
                 term: str,
                 scope_note: str = None,
                 qualifier: str = None,
                 is_preferred: bool = True):
        self.term = term
        self.scope_note = scope_note
        self.qualifier = qualifier
        self.is_preferred = is_preferred

        # Relaciones
        self.broader_terms: Set[ThesaurusTerm] = set()
        self.narrower_terms: Set[ThesaurusTerm] = set()
        self.related_terms: Set[ThesaurusTerm] = set()
        self.used_for_terms: Set[ThesaurusTerm] = set()
        self.use_term: Optional[ThesaurusTerm] = None

    def add_relation(self, relation_type: RelationType, term: 'ThesaurusTerm'):
        """Añade una relación con otro término"""
        if relation_type == RelationType.BT:
            self.broader_terms.add(term)
            term.narrower_terms.add(self)
        elif relation_type == RelationType.NT:
            self.narrower_terms.add(term)
            term.broader_terms.add(self)
        elif relation_type == RelationType.RT:
            self.related_terms.add(term)
            term.related_terms.add(self)
        elif relation_type == RelationType.UF:
            self.used_for_terms.add(term)
            term.use_term = self
        elif relation_type == RelationType.USE:
            self.use_term = term
            term.used_for_terms.add(self)

    def _get_all_terms(self, terms_set: Set[str], include_related: bool):
        """Método recursivo para recolectar todos los términos en una jerarquía."""
        # Añadir el término principal si es preferido o no tiene USE
        if self.is_preferred or not self.use_term:
            terms_set.add(f'"{self.term}"')

        # Añadir término USE si existe
        if self.use_term:
            terms_set.add(f'"{self.use_term.term}"')

        # Añadir términos UF (sinónimos)
        for t in self.used_for_terms:
            terms_set.add(f'"{t.term}"')

        # Opcionalmente añadir términos RT
        if include_related:
            for t in self.related_terms:
                terms_set.add(f'"{t.term}"')

        # Recursión para términos NT
        for nt in self.narrower_terms:
            nt._get_all_terms(terms_set, include_related)

    def build_query(self, include_related: bool = False, for_wos: bool = False) -> str:
        """Construye la parte de la consulta para este término y sus relaciones"""
        terms = set()
        self._get_all_terms(terms, include_related)

        # Construir la consulta
        if not terms:
            return f'"{self.term}"'

        terms_str = " OR ".join(sorted(list(terms)))
        # Para WoS, evitamos paréntesis extras en grupos pequeños
        if for_wos:
            return terms_str
        return f"({terms_str})" if len(terms) > 1 else terms_str

class ThesaurusBuilder:
    def __init__(self):
        self.facets: List[ThesaurusTerm] = []
        self.all_terms: Dict[str, ThesaurusTerm] = {}

    def add_term(self,
                 term: str,
                 scope_note: str = None,
                 qualifier: str = None,
                 is_preferred: bool = True) -> ThesaurusTerm:
        """Añade un nuevo término al tesauro"""
        if term in self.all_terms:
            return self.all_terms[term]

        new_term = ThesaurusTerm(term, scope_note, qualifier, is_preferred)
        self.all_terms[term] = new_term
        return new_term

    def add_facet(self, term: ThesaurusTerm):
        """Añade una faceta principal a la ecuación de búsqueda"""
        self.facets.append(term)

    def print_thesaurus_structure(self, term, level=0, visited=None):
        """Imprime la estructura jerárquica del tesauro.

        Args:
            term (ThesaurusTerm): El término a mostrar
            level (int): Nivel de indentación actual
            visited (set): Conjunto de términos ya visitados para evitar ciclos
        """
        if visited is None:
            visited = set()

        if term.term in visited:
            return
        visited.add(term.term)

        indent = "  " * level
        print(f"{indent}└── {term.term}")

        if term.scope_note:
            print(f"{indent}    SN: {term.scope_note}")

        if not term.is_preferred:
            print(f"{indent}    USE: {term.use_term.term}")

        if term.used_for_terms:
            print(f"{indent}    UF: {', '.join(t.term for t in term.used_for_terms)}")

        if term.related_terms:
            print(f"{indent}    RT: {', '.join(t.term for t in term.related_terms)}")

        for nt in term.narrower_terms:
            self.print_thesaurus_structure(nt, level + 1, visited)

    def build_search_equation(self, include_related: bool = False, database: str = 'generic') -> str:
        """
        Construye la ecuación de búsqueda completa, adaptada a la sintaxis de diferentes bases de datos.

        :param include_related: Si es True, incluye términos relacionados (RT).
        :param database: La base de datos de destino. Opciones: 'scopus', 'wos', 'ieee', 'sciencedirect', 'generic'.
        :return: La ecuación de búsqueda formateada.
        """
        if not self.facets:
            return ""

        # Construye la consulta para cada faceta
        facet_queries = [f"({facet.build_query(include_related)})" for facet in self.facets]

        if database == 'sciencedirect':
            # ScienceDirect tiene un límite de 8 operadores booleanos en total
            max_operators = 8
            num_facets = len(self.facets)

            # Necesitamos (num_facets - 1) operadores AND para conectar todas las facetas
            and_operators = num_facets - 1
            # Los operadores OR restantes se distribuyen entre las facetas
            remaining_or_ops = max_operators - and_operators
            # Calculamos cuántos operadores OR podemos usar por faceta
            or_ops_per_facet = remaining_or_ops // num_facets

            simplified_facets = []

            # Procesar cada faceta
            for facet in self.facets:
                # Recolectar y priorizar términos
                priority_terms = []

                # 1. Término principal (más importante)
                if facet.is_preferred:
                    priority_terms.append(f'"{facet.term}"')
                elif facet.use_term:
                    priority_terms.append(f'"{facet.use_term.term}"')

                # 2. Términos más específicos importantes (NT)
                def get_important_specific_terms(term, depth=0, max_depth=2):
                    if depth >= max_depth:
                        return
                    for nt in sorted(term.narrower_terms, key=lambda x: x.term):
                        if nt.is_preferred:
                            priority_terms.append(f'"{nt.term}"')
                        get_important_specific_terms(nt, depth + 1, max_depth)

                get_important_specific_terms(facet)

                # 3. Sinónimos más usados (UF)
                for t in sorted(facet.used_for_terms, key=lambda x: x.term)[:1]:
                    priority_terms.append(f'"{t.term}"')

                # 4. Un término relacionado importante si se solicita
                if include_related and facet.related_terms:
                    rt = min(facet.related_terms, key=lambda x: x.term)
                    if rt.is_preferred:
                        priority_terms.append(f'"{rt.term}"')

                # Seleccionar términos respetando el límite de operadores OR por faceta
                selected_terms = priority_terms[:or_ops_per_facet + 1]

                # Crear la subconsulta para esta faceta
                if len(selected_terms) > 1:
                    simplified_facets.append(f"({' OR '.join(selected_terms)})")
                else:
                    simplified_facets.append(selected_terms[0])

            # Unir todas las facetas con AND
            query_body = " AND ".join(simplified_facets)
            return f"TITLE-ABS-KEY({query_body})"

        # Une las facetas con AND para formar el cuerpo de la consulta
        query_body = " AND ".join(facet_queries)

        # Aplica el formato específico de la base de datos
        if database == 'scopus':
            # Scopus usa una sintaxis similar para buscar en título, resumen y palabras clave
            facet_queries = []
            for facet in self.facets:
                terms = facet.build_query(include_related=include_related)
                # Si hay múltiples términos, ya vendrán con paréntesis del método build_query
                facet_queries.append(terms)

            query_body = " AND ".join(facet_queries)
            return f"TITLE-ABS-KEY({query_body})"

        elif database == 'ieee':
            # IEEE Xplore prefiere un formato para su "Command Search"
            # Envolvemos cada faceta en ("All Metadata": ...) para la mejor compatibilidad
            ieee_facets = [f'{facet.build_query(include_related)}' for facet in self.facets]
            return " AND ".join(ieee_facets)

        elif database == 'wos':
            # Web of Science usa el campo TS (Topic) para buscar en título, resumen y palabras clave
            facet_queries = []
            for facet in self.facets:
                terms = facet.build_query(include_related=include_related, for_wos=True)
                facet_queries.append(f"({terms})")

            query_body = " AND ".join(facet_queries)
            return f"{query_body}"

        else: # 'generic' o cualquier otro valor
            # Formato genérico para Google Scholar o para pegar en campos de búsqueda avanzada
            return query_body

@dataclass(frozen=True)
class SearchTerm:
    value: str
    quoted: bool = False


@dataclass(frozen=True)
class BlockRef:
    key: str


@dataclass(frozen=True)
class AnyOf:
    items: tuple[object, ...]


@dataclass(frozen=True)
class AllOf:
    items: tuple[object, ...]


@dataclass(frozen=True)
class Near:
    left: object
    right: object
    distance: int


@dataclass(frozen=True)
class SearchBlock:
    key: str
    name: str
    expression: object
    rationale: str
    sources: tuple[str, ...]


@dataclass(frozen=True)
class SearchSubquery:
    key: str
    expression: object
    facet_keys: frozenset[str]


@dataclass(frozen=True)
class SearchProfile:
    key: str
    databases: tuple[str, ...]
    subqueries: tuple[SearchSubquery, ...]
    max_boolean_operators: int | None = None


@dataclass(frozen=True)
class SearchStrategy:
    version: str
    formulated_on: str
    blocks: dict[str, SearchBlock]
    expression: object
    profiles: dict[str, SearchProfile]
    rationale: str
    status: str
    query_suffixes: dict[str, str]
    interface_limits: dict[str, tuple[str, ...]]


def term(value: str) -> SearchTerm:
    """Crea un término y cita automáticamente frases de más de una palabra."""
    return SearchTerm(value=value, quoted=any(character.isspace() for character in value) or "-" in value)


def terms(*values: str) -> AnyOf:
    return AnyOf(tuple(term(value) for value in values))


REQUIRED_FACET_GROUPS = {
    "ai_analytics": {"T"},
    "imaging": {"M"},
    "prediction_or_quantification_task": {"P"},
    "severity_quality_or_yield": {"S", "Q", "Y", "O"},
    "crop_domain": {"H"},
}


def build_project_strategy() -> SearchStrategy:
    """Define la estrategia candidata de la RSL como única fuente de verdad."""
    blocks = {
        "T": SearchBlock(
            "T",
            "Inteligencia artificial y analítica",
            terms(
                "artificial intellig*", "machine learn*", "deep learn*",
            ),
            "Alinea AI con ML/DL; quimiometría, PLSR y los demás algoritmos se identifican durante el cribado y la extracción.",
            ("ISO/IEC 22989:2022", "IEEE Thesaurus, julio de 2025", "lenguaje libre"),
        ),
        "H": SearchBlock(
            "H",
            "Dominio hortícola y hortofrutícola",
            terms(
                "horticultur*", "fruit*", "vegetable*",
            ),
            "Representa el dominio elegible sin enumerar especies; el ciclo de cultivo se clasifica durante la extracción.",
            ("NALT local", "lenguaje libre"),
        ),
        "D": SearchBlock(
            "D",
            "Enfermedad y estrés biótico",
            terms(
                "diseas*", "pathogen*", "infect*",
            ),
            "Usa términos paraguas de enfermedad y estrés biótico sin enumerar patógenos.",
            ("NALT local", "lenguaje libre"),
        ),
        "M": SearchBlock(
            "M",
            "Imágenes para evaluación no destructiva",
            terms(
                "imag*", "hyperspectral*", "multispectral*", "spectroscop*",
            ),
            "Cubre de forma compacta imágenes y espectroscopía sin enumerar dispositivos o partes de la planta.",
            ("IEEE Thesaurus, julio de 2025", "NALT local", "lenguaje libre"),
        ),
        "Q": SearchBlock(
            "Q",
            "Calidad nutricional e interna",
            terms(
                "internal quality", "nutritional quality", "nutritional composition", "nutrient content",
                "macronutrient content", "micronutrient content", "protein content",
                "carbohydrate content", "lipid content", "vitamin content", "mineral content",
                "Brix", "soluble solid*", "dry matter",
            ),
            "Cubre calidad fisicoquímica y composición nutricional, incluidos macro y micronutrientes.",
            ("NALT local", "lenguaje libre"),
        ),
        "P": SearchBlock(
            "P",
            "Tarea de predicción o cuantificación",
            terms(
                "predict*", "quantif*",
            ),
            "Cubre las tareas objetivo; detección y conteo se evalúan como precursores durante el cribado sin ampliar por sí solos la recuperación.",
            ("IEEE Thesaurus, julio de 2025", "NALT local", "lenguaje libre"),
        ),
        "S": SearchBlock(
            "S",
            "Severidad y área afectada",
            terms(
                "sever*", "disease index", "lesion area", "affected area",
            ),
            "Operacionaliza la rama de severidad definida en el protocolo mediante daño y área afectada.",
            ("NALT local", "lenguaje libre"),
        ),
        "Y": SearchBlock(
            "Y",
            "Rendimiento",
            terms(
                "yield predic*", "yield estimat*",
            ),
            "Operacionaliza la rama de predicción o estimación de rendimiento definida en el protocolo.",
            ("NALT local", "lenguaje libre"),
        ),
    }

    expression = AllOf((
        BlockRef("T"),
        BlockRef("M"),
        BlockRef("P"),
        BlockRef("H"),
        AnyOf((
            AllOf((BlockRef("D"), BlockRef("S"))),
            BlockRef("Q"),
            BlockRef("Y"),
        )),
    ))
    all_facets = frozenset({"T", "M", "P", "H", "D", "S", "Q", "Y"})
    expanded_subqueries = (SearchSubquery("canonical", expression, all_facets),)
    standard_common = (
        terms("artificial intelligence", "machine learning", "deep learning"),
        terms("imaging", "spectroscopy", "hyperspectral", "multispectral"),
        terms("prediction", "quantification"),
        terms("horticulture", "fruit", "vegetable"),
    )
    standard_expression = AllOf(standard_common + (AnyOf((
        AllOf((term("disease"), terms("severity", "disease index", "lesion area", "affected area"))),
        terms(
                "internal quality", "nutritional quality", "nutritional composition", "nutrient content",
                "macronutrient content", "micronutrient content", "protein content",
                "carbohydrate content", "lipid content", "vitamin content", "mineral content",
                "Brix", "soluble solids", "dry matter",
        ),
        terms("yield prediction", "yield estimation"),
    )),))
    standard_subqueries = (SearchSubquery("canonical", standard_expression, all_facets),)
    core_expression = AllOf((
        term("machine learning"),
        terms("imaging", "spectroscopy"),
        term("crop"),
        term("prediction"),
        terms("disease severity", "quality", "nutrition", "yield"),
    ))
    core_subqueries = (SearchSubquery("canonical", core_expression, all_facets),)
    profiles = {
        "expanded": SearchProfile("expanded", ("scopus", "wos"), expanded_subqueries),
        "standard": SearchProfile("standard", ("ieee",), standard_subqueries),
        "core": SearchProfile("core", ("sciencedirect",), core_subqueries, 8),
    }
    strategy = SearchStrategy(
        "1.9",
        "2026-08-20",
        blocks,
        expression,
        profiles,
        "Consulta única por plataforma: tecnología, modalidad, tarea y dominio son obligatorios; severidad, calidad/composición nutricional y rendimiento son resultados alternativos.",
        "Congelada y ejecutada para captura y consolidación; supersedida por v2.2-candidate para continuar el flujo.",
        {},
        {},
    )
    validate_required_facets(strategy)
    return strategy


def build_refined_candidate_strategy() -> SearchStrategy:
    """Define v2.0 candidata sin sustituir la captura congelada v1.9."""
    previous = build_project_strategy()
    blocks = dict(previous.blocks)
    blocks["M"] = SearchBlock(
        "M",
        "Imágenes y espectroscopía para evaluación no destructiva",
        AnyOf((
            terms(
                "hyperspectral*", "multispectral*", "spectroscop*",
                "image analys*", "image process*", "digital imag*", "RGB imag*",
                "computer vision", "machine vision", "camera*", "photograph*",
                "image-based", "vision-based",
            ),
            Near(
                term("imag*"),
                terms("fruit*", "vegetable*", "horticultur*", "plant*", "crop*", "leaf", "leaves", "orchard*"),
                3,
            ),
        )),
        "Sustituye la raíz aislada imag* por descriptores IEEE de adquisición, análisis y visión; la raíz solo se admite próxima a contexto vegetal para reducir usos incidentales.",
        ("IEEE Thesaurus, julio de 2025, pp. 76, 116, 158, 273, 279-281 y 338", "lenguaje libre justificado"),
    )
    expression = AllOf((
        BlockRef("T"),
        BlockRef("M"),
        BlockRef("P"),
        BlockRef("H"),
        AnyOf((
            AllOf((BlockRef("D"), BlockRef("S"))),
            BlockRef("Q"),
            BlockRef("Y"),
        )),
    ))
    all_facets = frozenset({"T", "M", "P", "H", "D", "S", "Q", "Y"})
    expanded = (SearchSubquery("canonical", expression, all_facets),)
    ieee_modality = terms(
        "hyperspectral", "multispectral", "spectroscopy", "image analysis", "image processing",
        "digital imaging", "RGB imaging", "computer vision", "machine vision", "camera", "photography",
        "image-based", "vision-based", "fruit image", "fruit images", "vegetable image", "vegetable images",
        "plant image", "plant images", "crop image", "crop images", "leaf image", "leaf images",
        "orchard image", "orchard images",
    )
    ieee_expression = AllOf((
        terms("artificial intelligence", "machine learning", "deep learning"),
        ieee_modality,
        terms("prediction", "quantification"),
        terms("horticulture", "fruit", "vegetable"),
        AnyOf((
            AllOf((term("disease"), terms("severity", "disease index", "lesion area", "affected area"))),
            previous.blocks["Q"].expression,
            terms("yield prediction", "yield estimation"),
        )),
    ))
    ieee = (SearchSubquery("canonical", ieee_expression, all_facets),)
    sd_common = (
        term("machine learning"),
        terms("imaging", "spectroscopy"),
        terms("horticulture", "fruit", "vegetable"),
    )
    quality_pairs = {
        "quality-internal-brix": terms("internal quality", "Brix"),
        "quality-soluble-dry": terms("soluble solids", "dry matter"),
        "quality-nutritional": terms("nutritional quality", "nutritional composition"),
        "quality-nutrients-macro": terms("nutrient content", "macronutrient content"),
        "quality-micro-protein": terms("micronutrient content", "protein content"),
        "quality-carbohydrate-lipid": terms("carbohydrate content", "lipid content"),
        "quality-vitamin-mineral": terms("vitamin content", "mineral content"),
    }
    science_direct = (
        SearchSubquery(
            "severity",
            AllOf(sd_common + (terms("prediction", "quantification"), term("disease severity"))),
            frozenset({"T", "M", "P", "H", "D", "S"}),
        ),
        *(SearchSubquery(
            key,
            AllOf(sd_common + (term("prediction"), quality)),
            frozenset({"T", "M", "P", "H", "Q"}),
        ) for key, quality in quality_pairs.items()),
        SearchSubquery(
            "yield",
            AllOf(sd_common + (terms("yield prediction", "yield estimation"),)),
            frozenset({"T", "M", "P", "H", "Y"}),
        ),
    )
    profiles = {
        "refined-expanded": SearchProfile("refined-expanded", ("scopus", "wos"), expanded),
        "refined-standard": SearchProfile("refined-standard", ("ieee",), ieee),
        "refined-core": SearchProfile("refined-core", ("sciencedirect",), science_direct, 8),
    }
    strategy = SearchStrategy(
        "2.0-candidate",
        "2026-09-10",
        blocks,
        expression,
        profiles,
        "Conserva la relación de RQ1 y refina únicamente la modalidad. ScienceDirect separa las ramas de resultado en subconsultas que se unen y deduplican para conservar todos los conceptos dentro de su límite de ocho operadores booleanos.",
        "Candidata no ejecutada; supersedida por las formulaciones posteriores.",
        {
            "scopus": "AND (DOCTYPE(ar) OR DOCTYPE(cp))",
            "wos": "AND DT=(Article OR Proceedings Paper)",
        },
        {
            "ieee": ("Content Type: Journals", "Content Type: Conferences"),
            "sciencedirect": ("Article type: Research articles",),
        },
    )
    validate_required_facets(strategy)
    return strategy


def build_single_query_candidate_strategy() -> SearchStrategy:
    """Build one unfiltered query per database, including a compact ScienceDirect form."""
    previous = build_refined_candidate_strategy()
    expanded = profile_for_database("scopus", previous).subqueries
    ieee = profile_for_database("ieee", previous).subqueries
    all_facets = frozenset({"T", "M", "P", "H", "D", "S", "Q", "Y"})
    science_direct = (
        SearchSubquery(
            "canonical",
            AllOf((
                term("machine learning"),
                terms("imaging", "spectroscopy"),
                term("crop"),
                terms("prediction", "quantification"),
                terms("severity", "quality", "yield"),
            )),
            all_facets,
        ),
    )
    strategy = SearchStrategy(
        "2.1-candidate",
        "2026-09-14",
        previous.blocks,
        previous.expression,
        {
            "single-expanded": SearchProfile("single-expanded", ("scopus", "wos"), expanded),
            "single-standard": SearchProfile("single-standard", ("ieee",), ieee),
            "single-compact": SearchProfile("single-compact", ("sciencedirect",), science_direct, 8),
        },
        "Conserva la relación conceptual de RQ1, ejecuta una sola ecuación por base y no aplica filtros por tipo documental. ScienceDirect usa crop como término paraguas y representa las tres ramas de resultado dentro de su límite de ocho operadores booleanos; la delimitación hortícola se completa durante el cribado.",
        "Piloto, exportación e ingesta completados; supersedida por v2.2-candidate.",
        {},
        {},
    )
    validate_required_facets(strategy)
    return strategy


def build_targeted_single_query_candidate_strategy() -> SearchStrategy:
    """Build v2.2 with a more specific single ScienceDirect query."""
    previous = build_single_query_candidate_strategy()
    all_facets = frozenset({"T", "M", "P", "H", "D", "S", "Q", "Y"})
    science_direct = (
        SearchSubquery(
            "canonical",
            AllOf((
                term("machine learning"),
                terms("imaging", "spectroscopy"),
                terms("horticulture", "fruit", "vegetable"),
                terms("disease severity", "internal quality", "yield prediction"),
            )),
            all_facets,
        ),
    )
    strategy = SearchStrategy(
        "2.2-candidate",
        "2026-09-14",
        previous.blocks,
        previous.expression,
        {
            "targeted-expanded": SearchProfile(
                "targeted-expanded", ("scopus", "wos"), profile_for_database("scopus", previous).subqueries
            ),
            "targeted-standard": SearchProfile(
                "targeted-standard", ("ieee",), profile_for_database("ieee", previous).subqueries
            ),
            "targeted-compact": SearchProfile(
                "targeted-compact", ("sciencedirect",), science_direct, 8
            ),
        },
        "Conserva una sola ecuación sin filtros por tipo documental en cada base. Scopus, Web of Science e IEEE mantienen v2.1; ScienceDirect sustituye crop y resultados genéricos por dominio hortícola y frases de resultado específicas dentro de ocho operadores booleanos.",
        "Piloto, exportación, deduplicación y análisis de identificación completados; corpus operativo vigente para el cribado.",
        {},
        {},
    )
    validate_required_facets(strategy)
    return strategy


def block_references(expression: object) -> set[str]:
    if isinstance(expression, BlockRef):
        return {expression.key}
    if isinstance(expression, (AnyOf, AllOf)):
        return set().union(*(block_references(item) for item in expression.items))
    if isinstance(expression, Near):
        return block_references(expression.left) | block_references(expression.right)
    return set()


def missing_required_facets(facet_keys: set[str]) -> set[str]:
    return {
        name
        for name, alternatives in REQUIRED_FACET_GROUPS.items()
        if not facet_keys.intersection(alternatives)
    }


def validate_required_facets(strategy: SearchStrategy) -> None:
    errors: list[str] = []
    missing = missing_required_facets(block_references(strategy.expression))
    if missing:
        errors.append("canonical: " + ", ".join(sorted(missing)))
    for profile in strategy.profiles.values():
        for subquery in profile.subqueries:
            missing = missing_required_facets(set(subquery.facet_keys))
            if missing:
                errors.append(f"{profile.key}/{subquery.key}: " + ", ".join(sorted(missing)))
            if profile.max_boolean_operators is not None:
                operators = count_boolean_operators(subquery.expression, strategy.blocks)
                if operators > profile.max_boolean_operators:
                    errors.append(
                        f"{profile.key}/{subquery.key}: {operators} operadores exceden "
                        f"{profile.max_boolean_operators}"
                    )
    if errors:
        raise ValueError("Consultas sin todas las facetas obligatorias: " + "; ".join(errors))


def count_boolean_operators(expression: object, blocks: dict[str, SearchBlock] | None = None) -> int:
    if isinstance(expression, SearchTerm):
        return 0
    if isinstance(expression, BlockRef):
        return count_boolean_operators(blocks[expression.key], blocks) if blocks else 0
    if isinstance(expression, SearchBlock):
        return count_boolean_operators(expression.expression, blocks)
    if isinstance(expression, (AnyOf, AllOf)):
        return max(0, len(expression.items) - 1) + sum(
            count_boolean_operators(item, blocks) for item in expression.items
        )
    if isinstance(expression, Near):
        return (
            count_boolean_operators(expression.left, blocks)
            + count_boolean_operators(expression.right, blocks)
            + 1
        )
    raise TypeError(f"Expresión de búsqueda no soportada: {type(expression).__name__}")


def _render_term(search_term: SearchTerm, database: str) -> str:
    value = search_term.value
    if database in {"ieee", "sciencedirect"} and "*" in value:
        value = {
            "artificial intellig*": "artificial intelligence",
            "machine learn*": "machine learning",
            "deep learn*": "deep learning",
            "convolutional neural network*": "convolutional neural network",
            "random forest*": "random forest",
            "gradient boost*": "gradient boosting",
            "precision agricultur*": "precision agriculture",
            "smart farm*": "smart farming",
            "digital agricultur*": "digital agriculture",
            "crop monitor*": "crop monitoring",
            "crop*": "crop",
            "short cycle crop*": "short cycle crop",
            "short-cycle crop*": "short-cycle crop",
            "short duration crop*": "short duration crop",
            "short-season crop*": "short-season crop",
            "annual crop*": "annual crop",
            "seasonal crop*": "seasonal crop",
            "horticultur*": "horticulture",
            "fruit*": "fruit",
            "vegetable*": "vegetable",
            "orchard*": "orchard",
            "greenhouse*": "greenhouse",
            "plant disease*": "plant disease",
            "crop disease*": "crop disease",
            "foliar disease*": "foliar disease",
            "leaf disease*": "leaf disease",
            "fruit disease*": "fruit disease",
            "diseas*": "disease",
            "pathogen*": "pathogen",
            "infection*": "infection",
            "blight*": "blight",
            "mildew*": "mildew",
            "mold*": "mold",
            "mould*": "mould",
            "wilt*": "wilt",
            "canker*": "canker",
            "sever*": "severity",
            "quantif*": "quantification",
            "assess*": "assessment",
            "estimat*": "estimation",
            "segment*": "segmentation",
            "lesion*": "lesion",
            "detect*": "detection",
            "diagnos*": "diagnosis",
            "classif*": "classification",
            "predict*": "prediction",
            "chemometric*": "chemometrics",
            "hyperspectral*": "hyperspectral",
            "multispectral*": "multispectral",
            "digital imag*": "digital imaging",
            "leaf imag*": "leaf imaging",
            "fruit imag*": "fruit imaging",
            "plant imag*": "plant imaging",
            "RGB imag*": "RGB imaging",
            "color imag*": "color imaging",
            "visible imag*": "visible imaging",
            "hyperspectral imag*": "hyperspectral imaging",
            "multispectral imag*": "multispectral imaging",
            "near infrared imag*": "near infrared imaging",
            "thermal imag*": "thermal imaging",
            "image analys*": "image analysis",
            "photograph*": "photograph",
            "camera*": "camera",
            "smartphone*": "smartphone",
            "spectroscop*": "spectroscopy",
            "spectral imag*": "spectral imaging",
            "nutrient*": "nutrient",
            "physicochemical propert*": "physicochemical properties",
            "soluble solid*": "soluble solids",
            "sugar*": "sugar",
            "carbohydrate*": "carbohydrate",
            "protein*": "protein",
            "vitamin*": "vitamin",
            "mineral*": "mineral",
            "chlorophyll*": "chlorophyll",
            "carotenoid*": "carotenoid",
            "phenolic*": "phenolic",
            "antioxidant*": "antioxidant",
            "monitor*": "monitoring",
            "regress*": "regression",
            "map*": "mapping",
            "disease sever*": "disease severity",
            "severity assess*": "severity assessment",
            "severity estimat*": "severity estimation",
            "symptom quantif*": "symptom quantification",
            "severity level*": "severity level",
            "disease grade*": "disease grade",
            "disease stage*": "disease stage",
            "damage assess*": "damage assessment",
            "grad*": "grading",
            "scor*": "scoring",
            "yield predic*": "yield prediction",
            "yield estimat*": "yield estimation",
            "yield forecast*": "yield forecast",
            "yield loss*": "yield loss",
            "production loss*": "production loss",
            "productiv*": "productivity",
            "harvest*": "harvest",
            "harvest predict*": "harvest prediction",
            "production forecast*": "production forecast",
            "biomass estimat*": "biomass estimation",
            "fruit count*": "fruit count",
            "forecast*": "forecast",
        }.get(value, value.removesuffix("*"))
    quoted = search_term.quoted or any(character.isspace() for character in value)
    token = f'"{value}"' if quoted else value
    if database == "ieee":
        return f'"All Metadata":{token}'
    return token


def render_expression(expression: object, database: str, blocks: dict[str, SearchBlock]) -> str:
    if isinstance(expression, SearchTerm):
        return _render_term(expression, database)
    if isinstance(expression, BlockRef):
        return render_expression(blocks[expression.key].expression, database, blocks)
    if isinstance(expression, AnyOf):
        return "(" + " OR ".join(render_expression(item, database, blocks) for item in expression.items) + ")"
    if isinstance(expression, AllOf):
        return "(" + " AND ".join(render_expression(item, database, blocks) for item in expression.items) + ")"
    if isinstance(expression, Near):
        if database == "scopus":
            operator = f"W/{expression.distance}"
        elif database == "wos":
            operator = f"NEAR/{expression.distance}"
        else:
            operator = f"NEAR/{expression.distance}"
        return (
            "(" + render_expression(expression.left, database, blocks) + f" {operator} "
            + render_expression(expression.right, database, blocks) + ")"
        )
    raise TypeError(f"Expresión de búsqueda no soportada: {type(expression).__name__}")


def profile_for_database(database: str, strategy: SearchStrategy) -> SearchProfile:
    matches = [profile for profile in strategy.profiles.values() if database in profile.databases]
    if len(matches) != 1:
        raise ValueError(f"La base {database} debe tener exactamente un perfil; encontrados: {len(matches)}")
    return matches[0]


def render_strategy(database: str, strategy: SearchStrategy, subquery_id: str) -> str:
    profile = profile_for_database(database, strategy)
    matches = [subquery for subquery in profile.subqueries if subquery.key == subquery_id]
    if len(matches) != 1:
        raise ValueError(f"Subconsulta no soportada para {database}: {subquery_id}")
    body = render_expression(matches[0].expression, database, strategy.blocks)
    if database == "scopus":
        query = f"TITLE-ABS-KEY{body}"
    elif database == "wos":
        query = f"TS={body}"
    elif database in {"ieee", "sciencedirect"}:
        query = body
    else:
        raise ValueError(f"Base no soportada: {database}")
    suffix = strategy.query_suffixes.get(database)
    return f"{query} {suffix}" if suffix else query


def render_strategies(database: str, strategy: SearchStrategy) -> list[tuple[str, str]]:
    profile = profile_for_database(database, strategy)
    return [
        (subquery.key, render_strategy(database, strategy, subquery.key))
        for subquery in profile.subqueries
    ]


def generated_markdown(strategy: SearchStrategy) -> dict[str, str]:
    header = (
        "<!-- Salida generada por thesaurus_builder.py; no editar manualmente. -->\n\n"
        f"Versión de estrategia: `{strategy.version}`. Formulada: {strategy.formulated_on}. "
        f"Estado: {strategy.status}\n\n"
    )
    documents: dict[str, str] = {}

    block_lines = ["# Bloques generados", ""]
    for block in strategy.blocks.values():
        block_lines.extend((
            f"## {block.key}. {block.name}", "",
            f"Fuentes: {', '.join(block.sources)}.", "",
            f"Justificación: {block.rationale}", "", "```text",
            render_expression(block.expression, "generic", strategy.blocks), "```", "",
        ))
    documents["00_bloques.md"] = header + "\n".join(block_lines).rstrip() + "\n"

    equation_lines = [
        "# Modelo conceptual y consultas por plataforma",
        "",
        strategy.rationale,
        "",
        "```text",
        render_expression(strategy.expression, "generic", strategy.blocks),
        "```",
        "",
        "## Perfiles por plataforma",
        "",
        "| Perfil | Bases | Operadores booleanos |",
        "|---|---|---:|",
    ]
    for profile in strategy.profiles.values():
        operator_counts = [count_boolean_operators(query.expression, strategy.blocks) for query in profile.subqueries]
        equation_lines.append(
            f"| `{profile.key}` | {', '.join(profile.databases)} | "
            f"{min(operator_counts)}" + (f"-{max(operator_counts)}" if min(operator_counts) != max(operator_counts) else "") + " |"
        )
    documents["01_ecuacion.md"] = header + "\n".join(equation_lines) + "\n"

    names = {
        "scopus": "Scopus",
        "wos": "Web of Science Core Collection",
        "ieee": "IEEE Xplore Command Search",
        "sciencedirect": "ScienceDirect Advanced Search",
    }
    for database, title in names.items():
        profile = profile_for_database(database, strategy)
        lines = [
            f"# Ecuación generada para {title}", "",
            f"Perfil: `{profile.key}`.", "",
        ]
        if database == "sciencedirect":
            lines.extend((
                "Ejecutar la ecuación en el campo **Title, abstract, or author-specified keywords**.", "",
            ))
        limits = strategy.interface_limits.get(database, ())
        if limits:
            lines.extend(("Límites de interfaz:", "", *(f"- {item}" for item in limits), ""))
        for query in profile.subqueries:
            lines.extend((
                f"## {query.key}", "",
                f"Operadores booleanos: {count_boolean_operators(query.expression, strategy.blocks)}.", "",
                "```text", render_strategy(database, strategy, query.key), "```", "",
            ))
        documents[f"{database}.md"] = header + "\n".join(lines).rstrip() + "\n"
    return documents


def write_generated_docs(
    output_dir: Path,
    check: bool = False,
    strategy: SearchStrategy | None = None,
) -> list[str]:
    expected = generated_markdown(strategy or build_project_strategy())
    stale: list[str] = []
    for name, content in expected.items():
        path = output_dir / name
        if not path.exists() or path.read_text(encoding="utf-8") != content:
            stale.append(name)
            if not check:
                output_dir.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")
    obsolete = output_dir / "01_familias.md"
    if obsolete.exists():
        if check:
            stale.append(obsolete.name)
        else:
            obsolete.unlink()
    return stale


def main() -> int:
    default_output = Path(__file__).resolve().parent / "metodologia_busqueda" / "ecuaciones_generadas"
    parser = argparse.ArgumentParser(description="Construye las ecuaciones canónicas de la RSL")
    parser.add_argument("--database", choices=("scopus", "wos", "ieee", "sciencedirect"))
    parser.add_argument(
        "--strategy",
        choices=("v1.9", "v2.0-candidate", "v2.1-candidate", "v2.2-candidate"),
        default="v1.9",
    )
    parser.add_argument("--check-docs", action="store_true")
    parser.add_argument("--output-dir", type=Path, default=default_output)
    args = parser.parse_args()
    if args.check_docs:
        strategy = (
            build_targeted_single_query_candidate_strategy()
            if args.strategy == "v2.2-candidate"
            else build_single_query_candidate_strategy()
            if args.strategy == "v2.1-candidate"
            else build_refined_candidate_strategy()
            if args.strategy == "v2.0-candidate"
            else build_project_strategy()
        )
        stale = write_generated_docs(args.output_dir, check=True, strategy=strategy)
        if stale:
            print("Documentación desactualizada: " + ", ".join(stale))
            return 1
        print("Documentación sincronizada")
        return 0

    strategy = (
        build_targeted_single_query_candidate_strategy()
        if args.strategy == "v2.2-candidate"
        else build_single_query_candidate_strategy()
        if args.strategy == "v2.1-candidate"
        else build_refined_candidate_strategy()
        if args.strategy == "v2.0-candidate"
        else build_project_strategy()
    )
    databases = (args.database,) if args.database else ("scopus", "wos", "ieee", "sciencedirect")
    for database in databases:
        for subquery_id, query in render_strategies(database, strategy):
            print(f"\n===== {database.upper()} / {subquery_id} =====")
            print(query)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
