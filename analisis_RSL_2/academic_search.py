"""Ejecucion asistida y auditable de busquedas academicas con Playwright."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import subprocess
import sys
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable
from urllib.parse import quote

try:
    from playwright.sync_api import Locator, Page, TimeoutError as PlaywrightTimeoutError
    from playwright.sync_api import sync_playwright
except ImportError:  # Permite validar configuracion sin instalar Playwright.
    Locator = Page = object  # type: ignore[assignment,misc]
    PlaywrightTimeoutError = RuntimeError
    sync_playwright = None


ROOT = Path(__file__).resolve().parent
DEFAULT_CONFIG = ROOT / "search_automation" / "databases.json"
DEFAULT_LOG = ROOT / "search_automation" / "search_log.csv"
DEFAULT_EXPORT_LOG = ROOT / "search_automation" / "search_export_log.csv"
DEFAULT_DOWNLOADS = ROOT / "csv" / "search_exports"
DEFAULT_PROFILES = ROOT / ".playwright_profiles"


@dataclass(frozen=True)
class DatabaseConfig:
    name: str
    url: str
    query_locators: tuple[dict[str, str], ...]
    search_locators: tuple[dict[str, str], ...]
    result_count_patterns: tuple[str, ...]


@dataclass
class SearchRun:
    search_run_id: str
    source: str
    platform: str
    searched_at_utc: str
    query: str
    filters: str
    search_family_id: str = ""
    subquery_id: str = ""
    query_version: str = ""
    results_reported: str = ""
    export_file: str = ""
    export_sha256: str = ""
    status: str = "started"
    notes: str = ""


@dataclass
class ExportRun:
    export_id: str
    search_run_id: str
    part_number: str
    range_start: str
    range_end: str
    partition_filter: str
    format: str
    fields_exported: str
    records_requested: str
    records_exported: str
    export_file: str
    file_name: str
    file_size: str
    sha256: str
    downloaded_at_utc: str
    status: str
    notes: str


def load_configs(path: Path) -> dict[str, DatabaseConfig]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    configs: dict[str, DatabaseConfig] = {}
    required = {"name", "url", "query_locators", "search_locators", "result_count_patterns"}
    for key, value in raw.items():
        missing = required - value.keys()
        if missing:
            raise ValueError(f"Configuracion {key!r} incompleta: {', '.join(sorted(missing))}")
        configs[key] = DatabaseConfig(
            name=value["name"],
            url=value["url"],
            query_locators=tuple(value["query_locators"]),
            search_locators=tuple(value["search_locators"]),
            result_count_patterns=tuple(value["result_count_patterns"]),
        )
    return configs


def read_query(query: str | None, query_file: Path | None) -> str:
    if bool(query) == bool(query_file):
        raise ValueError("Indique exactamente uno entre --query y --query-file")
    value = query if query is not None else query_file.read_text(encoding="utf-8")
    value = value.strip()
    if not value:
        raise ValueError("La ecuacion de busqueda esta vacia")
    return value


def resolve_query(args: argparse.Namespace) -> tuple[str, str, str, str]:
    queries = resolve_queries(args)
    if len(queries) != 1:
        raise ValueError("Seleccione una subconsulta canónica con --subquery")
    return queries[0]


def resolve_queries(args: argparse.Namespace) -> list[tuple[str, str, str, str]]:
    if args.canonical:
        from thesaurus_builder import (
            build_project_strategy,
            build_refined_candidate_strategy,
            build_single_query_candidate_strategy,
            build_targeted_single_query_candidate_strategy,
            profile_for_database,
            render_strategies,
        )

        strategy_name = getattr(args, "strategy", "v1.9")
        strategy = (
            build_targeted_single_query_candidate_strategy()
            if strategy_name == "v2.2-candidate"
            else build_single_query_candidate_strategy()
            if strategy_name == "v2.1-candidate"
            else build_refined_candidate_strategy()
            if strategy_name == "v2.0-candidate"
            else build_project_strategy()
        )
        rendered = render_strategies(args.database, strategy)
        selected_subquery = getattr(args, "subquery", None)
        if selected_subquery:
            rendered = [item for item in rendered if item[0] == selected_subquery]
            if not rendered:
                raise ValueError(
                    f"Subconsulta {selected_subquery!r} no disponible para {args.database} en {strategy.version}"
                )
        profile = profile_for_database(args.database, strategy)
        track_subqueries = strategy.version != "1.9"
        return [
            (query, profile.key if track_subqueries else "", subquery_id if track_subqueries else "", strategy.version)
            for subquery_id, query in rendered
        ]
    if getattr(args, "subquery", None):
        raise ValueError("--subquery solo puede usarse junto con --canonical")
    return [(read_query(args.query, args.query_file), "", "", "")]


def locate(page: Page, candidates: Iterable[dict[str, str]]) -> Locator:
    errors: list[str] = []
    for candidate in candidates:
        kind, value = next(iter(candidate.items()))
        if kind == "label":
            locator = page.get_by_label(re.compile(value, re.IGNORECASE)).first
        elif kind == "role_button":
            locator = page.get_by_role("button", name=re.compile(value, re.IGNORECASE)).first
        elif kind == "role_textbox":
            locator = page.get_by_role("textbox", name=re.compile(value, re.IGNORECASE)).first
        elif kind == "placeholder":
            locator = page.get_by_placeholder(re.compile(value, re.IGNORECASE)).first
        elif kind == "css":
            locator = page.locator(value).first
        else:
            errors.append(f"tipo desconocido {kind!r}")
            continue
        try:
            if locator.is_visible(timeout=1_500):
                return locator
        except PlaywrightTimeoutError:
            pass
        errors.append(f"{kind}={value!r}")
    raise RuntimeError("No se encontro un control visible; intentos: " + ", ".join(errors))


def wait_for_locator(page: Page, candidates: Iterable[dict[str, str]], timeout_ms: int) -> Locator:
    deadline = time.monotonic() + timeout_ms / 1000
    last_error: Exception | None = None
    while time.monotonic() < deadline:
        try:
            return locate(page, candidates)
        except RuntimeError as exc:
            last_error = exc
            page.wait_for_timeout(1_000)
    raise RuntimeError(f"El formulario no aparecio tras esperar autenticacion: {last_error}")


def dismiss_cookie_banner(page: Page) -> None:
    selectors = (
        "#onetrust-reject-all-handler",
        ".ot-pc-refuse-all-handler",
        "button:has-text('Reject Non-Essential')",
        "#save-preference-btn-handler",
        "button:has-text('Confirm My Choices')",
        "#onetrust-accept-btn-handler",
        "#accept-recommended-btn-handler",
        "#onetrust-pc-btn-handler + * button",
        "#onetrust-close-btn-container button",
        ".ot-close-icon",
    )
    for selector in selectors:
        button = page.locator(selector).first
        try:
            if button.is_visible(timeout=500):
                button.click(timeout=2_000, force=True)
                page.wait_for_timeout(500)
                return
        except Exception:
            pass


def click_search(page: Page, candidates: Iterable[dict[str, str]], timeout_ms: int) -> None:
    deadline = time.monotonic() + timeout_ms / 1000
    last_error: Exception | None = None
    while time.monotonic() < deadline:
        dismiss_cookie_banner(page)
        try:
            locate(page, candidates).click(timeout=min(10_000, timeout_ms))
            return
        except PlaywrightTimeoutError as exc:
            last_error = exc
            page.wait_for_timeout(1_000)
    raise RuntimeError(f"No se pudo activar el boton oficial de busqueda: {last_error}")


def wait_for_manual_search(page: Page, timeout_ms: int) -> None:
    initial_url = page.url
    print("La ecuacion esta lista. Presione manualmente Search en la ventana; se esperara el resultado.")
    deadline = time.monotonic() + timeout_ms / 1000
    while time.monotonic() < deadline:
        page.wait_for_timeout(1_000)
        body_text = page.locator("body").inner_text(timeout=min(timeout_ms, 10_000))
        history_changed = "Session Queries" in body_text and "Your history is currently empty." not in body_text
        if page.url != initial_url or history_changed or detect_access_block(body_text) or detect_execution_error(body_text):
            return
    raise RuntimeError("No se detecto el clic manual ni una respuesta de la plataforma dentro del plazo")


def extract_result_count(text: str, patterns: Iterable[str]) -> str:
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return re.sub(r"[^0-9]", "", match.group("count"))
    no_result_messages = (
        "no results found",
        "no matching results were found",
        "no documents matching your keywords were found",
    )
    if any(message in text.casefold() for message in no_result_messages):
        return "0"
    return ""


def wait_for_result_state(
    page: Page,
    patterns: Iterable[str],
    timeout_ms: int,
) -> tuple[str, str]:
    """Espera una respuesta observable sin asumir una latencia fija de la plataforma."""
    deadline = time.monotonic() + timeout_ms / 1000
    last_body = ""
    while time.monotonic() < deadline:
        last_body = page.locator("body").inner_text(timeout=min(timeout_ms, 10_000))
        count = extract_result_count(last_body, patterns)
        if count or detect_access_block(last_body) or detect_execution_error(last_body):
            return last_body, count
        page.wait_for_timeout(1_000)
    return last_body, ""


def print_count_diagnostics(page: Page) -> None:
    selector = (
        "[data-ta*='count' i], [data-ta*='result' i], "
        "[data-testid*='count' i], [data-testid*='result' i], "
        "[aria-label*='result' i], [class*='result-count' i], [class*='results-count' i]"
    )
    entries = page.locator(selector).evaluate_all(
        """elements => elements.slice(0, 40).map(element => ({
            tag: element.tagName,
            dataTa: element.getAttribute('data-ta'),
            dataTestid: element.getAttribute('data-testid'),
            ariaLabel: element.getAttribute('aria-label'),
            className: String(element.className || '').slice(0, 120),
            text: String(element.innerText || element.textContent || '').trim().slice(0, 200)
        }))"""
    )
    print("Diagnostico de elementos de conteo/resultados:")
    print(json.dumps(entries, ensure_ascii=False, indent=2))
    body_text = page.locator("body").inner_text(timeout=10_000)
    interface_lines = [
        line.strip()
        for line in body_text.splitlines()
        if re.search(r"result|record|document|history|quer|error|invalid|limit|maximum", line, re.IGNORECASE)
    ][:80]
    controls = page.locator("button[data-ta], textarea, [contenteditable='true']").evaluate_all(
        """elements => elements.slice(0, 80).map(element => ({
            tag: element.tagName,
            dataTa: element.getAttribute('data-ta'),
            id: element.id,
            ariaLabel: element.getAttribute('aria-label'),
            text: String(element.innerText || element.textContent || '').trim().slice(0, 120),
            value: String(element.value || '').slice(0, 200)
        }))"""
    )
    navigation = page.locator("a, button, [role='tab']").evaluate_all(
        """elements => elements.filter(element => /document|advanced|query builder/i.test(
            String(element.innerText || element.textContent || '')
        )).slice(0, 40).map(element => ({
            tag: element.tagName,
            role: element.getAttribute('role'),
            href: element.getAttribute('href'),
            dataTa: element.getAttribute('data-ta'),
            ariaSelected: element.getAttribute('aria-selected'),
            ariaCurrent: element.getAttribute('aria-current'),
            className: String(element.className || '').slice(0, 160),
            text: String(element.innerText || element.textContent || '').trim().slice(0, 120)
        }))"""
    )
    print(json.dumps(
        {
            "url": page.url,
            "title": page.title(),
            "interface_lines": interface_lines,
            "controls": controls,
            "navigation": navigation,
        },
        ensure_ascii=False,
        indent=2,
    ))


def detect_access_block(text: str, url: str = "") -> str:
    if "login.microsoftonline.com" in url.casefold():
        return "Microsoft SSO authentication required"
    messages = (
        "There is unusual activity coming from your institution",
        "Please verify you are human",
        "CAPTCHA",
    )
    return next((message for message in messages if message.casefold() in text.casefold()), "")


def detect_execution_error(text: str) -> str:
    messages = (
        "Server.unexpectedError",
        "An unexpected error occurred",
        "Unable to complete your search",
    )
    return next((message for message in messages if message.casefold() in text.casefold()), "")


def wait_for_manual_verification(page: Page, timeout_ms: int) -> str:
    """Espera intervención humana sin interactuar con el reto de acceso."""
    body_text = page.locator("body").inner_text(timeout=timeout_ms)
    access_block = detect_access_block(body_text, page.url)
    if not access_block:
        return ""

    print("Verificacion humana detectada. Completela manualmente en la ventana; se esperara sin automatizar el reto.")
    deadline = time.monotonic() + timeout_ms / 1000
    while time.monotonic() < deadline:
        page.wait_for_timeout(1_000)
        body_text = page.locator("body").inner_text(timeout=min(timeout_ms, 10_000))
        access_block = detect_access_block(body_text, page.url)
        if not access_block:
            print("Verificacion completada; se reanuda la busqueda.")
            return ""
    return access_block


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def append_log(path: Path, run: SearchRun) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(asdict(run))
    write_header = not path.exists() or path.stat().st_size == 0
    with path.open("a", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        if write_header:
            writer.writeheader()
        writer.writerow(asdict(run))


def append_export_log(path: Path, export: ExportRun) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(asdict(export))
    write_header = not path.exists() or path.stat().st_size == 0
    with path.open("a", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        if write_header:
            writer.writeheader()
        writer.writerow(asdict(export))


def wait_for_supervised_download(
    page: Page,
    destination: Path,
    timeout_ms: int,
    database: str,
    run: SearchRun,
) -> Path:
    destination.mkdir(parents=True, exist_ok=True)
    downloads: list[object] = []
    page.on("download", lambda download: downloads.append(download))
    print(
        "Configure el exporte completo y confirme la descarga en el navegador. "
        "El asistente ya esta escuchando el archivo; no cierre la ventana."
    )
    deadline = time.monotonic() + timeout_ms / 1000
    while not downloads and time.monotonic() < deadline:
        page.wait_for_timeout(500)
    if not downloads:
        raise RuntimeError("No se detecto una descarga oficial dentro del plazo configurado")
    return save_download(downloads[0], destination, database, run)


def save_download(download: object, destination: Path, database: str, run: SearchRun) -> Path:
    suffix = Path(download.suggested_filename).suffix.casefold() or ".dat"
    query_id = run.subquery_id or run.search_family_id or ("canonical" if run.query_version else "custom")
    version = run.query_version or "custom"
    target = destination / f"{database}_v{version}_{query_id}_{run.search_run_id}_part-001{suffix}"
    if target.exists():
        stamp = datetime.now().strftime("%H%M%S%f")
        target = target.with_stem(f"{target.stem}_{stamp}")
    download.save_as(target)
    return target


def download_ieee_results(
    page: Page,
    destination: Path,
    timeout_ms: int,
    database: str,
    run: SearchRun,
    maximum: int,
) -> Path | None:
    if not run.results_reported:
        run.notes = f"{run.notes} Exporte omitido: conteo no confirmado.".strip()
        return None
    count = int(run.results_reported)
    if count == 0:
        run.notes = f"{run.notes} Exporte omitido: consulta sin resultados.".strip()
        return None
    if count > maximum:
        run.notes = f"{run.notes} Exporte omitido: {count} supera el umbral {maximum}.".strip()
        return None
    page.get_by_role("button", name="Export", exact=True).click()
    page.wait_for_timeout(500)
    with page.expect_download(timeout=timeout_ms) as download_info:
        page.get_by_role("button", name="Download", exact=True).click()
    return save_download(download_info.value, destination, database, run)


def download_sciencedirect_results(
    page: Page,
    destination: Path,
    timeout_ms: int,
    database: str,
    run: SearchRun,
    maximum: int,
    export_format: str,
) -> Path | None:
    if not run.results_reported:
        run.notes = f"{run.notes} Exporte omitido: conteo no confirmado.".strip()
        return None
    count = int(run.results_reported)
    if count == 0:
        run.notes = f"{run.notes} Exporte omitido: consulta sin resultados.".strip()
        return None
    if count > maximum:
        run.notes = f"{run.notes} Exporte omitido: {count} supera el umbral {maximum}.".strip()
        return None
    page.locator("#select-all-results").check(force=True)
    page.locator("button[data-aa-button='srp-export-multi-expand']").click()
    with page.expect_download(timeout=timeout_ms) as download_info:
        page.locator(f"button[data-aa-button='srp-export-multi-{export_format.casefold()}']").click()
    return save_download(download_info.value, destination, database, run)


def build_run(
    database: str,
    config: DatabaseConfig,
    query_data: tuple[str, str, str, str],
    filters: str,
) -> SearchRun:
    query, family_id, subquery_id, query_version = query_data
    now = datetime.now(timezone.utc)
    return SearchRun(
        search_run_id=f"{database}_{now.strftime('%Y%m%dT%H%M%S%fZ')}_{subquery_id or ('canonical' if query_version else 'custom')}",
        source=config.name,
        platform=config.name,
        searched_at_utc=now.isoformat(),
        query=query,
        filters=filters,
        search_family_id=family_id,
        subquery_id=subquery_id,
        query_version=query_version,
    )


def prepare_page(page: Page, config: DatabaseConfig, args: argparse.Namespace, first_query: bool) -> Locator:
    page.goto(config.url, wait_until="domcontentloaded", timeout=args.timeout)
    page.wait_for_timeout(3_000)
    if args.database == "ieee":
        reject = page.get_by_text("Reject Non-Essential", exact=True)
        if reject.count() and reject.first.is_visible():
            reject.first.click()
        command_search = page.get_by_text("Command Search", exact=True)
        if command_search.count() and command_search.last.is_visible():
            command_search.last.click()
            page.wait_for_timeout(1_000)
    if args.wait_for_login or not first_query:
        if first_query:
            print("Complete el acceso institucional en la ventana; la busqueda continuara automaticamente.")
        query_control = wait_for_locator(page, config.query_locators, args.login_timeout)
    elif args.no_login_pause:
        page.wait_for_timeout(args.login_wait)
        query_control = locate(page, config.query_locators)
    else:
        print("Complete login, SSO, MFA o consentimiento si aparecen.")
        input("Pulse Enter cuando la pagina de busqueda este lista...")
        query_control = locate(page, config.query_locators)
    dismiss_cookie_banner(page)
    return query_control


def relative_to_root(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path.resolve())


def execute(args: argparse.Namespace) -> int:
    configs = load_configs(args.config)
    config = configs[args.database]
    queries = resolve_queries(args)
    if len(queries) > 1 and (args.record_manual_count is not None or args.system_browser):
        raise ValueError("Seleccione una consulta con --subquery para este modo de ejecución")
    if args.capture_export and args.auto_export:
        raise ValueError("Use solo uno entre --capture-export y --auto-export")
    if args.validate_only:
        print(
            json.dumps(
                {
                    "database": args.database,
                    "url": config.url,
                    "queries": [
                        {"family": family, "subquery": subquery, "version": version, "query": query}
                        for query, family, subquery, version in queries
                    ],
                },
                indent=2,
            )
        )
        return 0
    if args.record_manual_count is not None:
        normalized_count = re.sub(r"[^0-9]", "", args.record_manual_count)
        if not normalized_count:
            raise ValueError("--record-manual-count requiere un conteo numerico")
        run = build_run(args.database, config, queries[0], args.filters)
        run.results_reported = normalized_count
        run.status = "searched"
        run.notes = "Ejecucion supervisada en navegador; ecuacion, filtros y conteo confirmados manualmente."
        append_log(args.log, run)
        print(f"Corrida manual registrada: {run.search_run_id} ({normalized_count} resultados)")
        return 0
    if not args.acknowledge_terms:
        raise ValueError("Use --acknowledge-terms tras verificar que su licencia permite este uso")
    if args.system_browser:
        query = queries[0][0]
        browser_targets = [config.url]
        copied = False
        try:
            subprocess.run(
                ["wl-copy"], input=query, text=True, check=True,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            copied = True
        except (OSError, subprocess.CalledProcessError):
            args.manual_query_file.parent.mkdir(parents=True, exist_ok=True)
            args.manual_query_file.write_text(query + "\n", encoding="utf-8")
            browser_targets.append(args.manual_query_file.resolve().as_uri())
        subprocess.Popen(
            [args.system_browser_executable, "--new-window", *browser_targets],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        if copied:
            print("Ecuacion copiada al portapapeles.")
        else:
            print(f"Portapapeles no disponible; ecuacion abierta desde {args.manual_query_file}.")
        print(f"{args.system_browser_executable} abierto en {config.url}")
        print("Pegue la ecuacion, pulse Search y use la exportacion oficial. Esta accion aun no se registra como busqueda ejecutada.")
        return 0
    if sync_playwright is None:
        raise RuntimeError("Playwright no esta instalado; ejecute: pip install playwright && playwright install chromium")

    profile = args.profile_dir / (args.profile_name or args.database)
    profile.mkdir(parents=True, exist_ok=True)
    failures = 0
    attempted = 0
    completed = 0
    with sync_playwright() as playwright:
        launch_options = {
            "user_data_dir": profile,
            "headless": args.headless,
            "accept_downloads": True,
            "slow_mo": args.slow_mo,
        }
        if args.browser_channel != "chromium":
            launch_options["channel"] = args.browser_channel
        context = playwright.chromium.launch_persistent_context(**launch_options)
        page = context.pages[0] if context.pages else context.new_page()
        for index, query_data in enumerate(queries):
            attempted += 1
            run = build_run(args.database, config, query_data, args.filters)
            if args.browser_channel != "chromium":
                run.notes = f"Canal navegador: {args.browser_channel}."
            try:
                query = query_data[0]
                if args.database == "sciencedirect":
                    search_url = f"{config.url.removesuffix('/advanced')}?tak={quote(query)}&show=100"
                    page.goto(search_url, wait_until="domcontentloaded", timeout=args.timeout)
                    page.wait_for_timeout(3_000)
                    dismiss_cookie_banner(page)
                    query_control = None
                else:
                    query_control = prepare_page(page, config, args, first_query=index == 0)
                access_block = detect_access_block(
                    page.locator("body").inner_text(timeout=args.timeout), page.url
                )
                if access_block and args.wait_for_login:
                    access_block = wait_for_manual_verification(page, args.verification_timeout)
                    if not access_block and query_control is not None:
                        query_control = wait_for_locator(page, config.query_locators, args.login_timeout)
                if access_block:
                    run.status = "blocked"
                    run.notes = f"Verificacion humana requerida antes de buscar: {access_block}"
                    append_log(args.log, run)
                    failures += 1
                    break
                if query_control is not None:
                    try:
                        query_control.fill(query)
                    except Exception:
                        query_control.evaluate("element => element.focus()")
                        page.keyboard.insert_text(query)
                    dismiss_cookie_banner(page)
                    if args.manual_search:
                        wait_for_manual_search(page, args.verification_timeout)
                    else:
                        click_search(page, config.search_locators, args.timeout)
                page.wait_for_load_state("domcontentloaded", timeout=args.timeout)
                page.wait_for_timeout(args.results_wait)
                body_text, detected_count = wait_for_result_state(
                    page, config.result_count_patterns, args.results_timeout
                )
                access_block = detect_access_block(body_text, page.url)
                if access_block and args.wait_for_login:
                    access_block = wait_for_manual_verification(page, args.verification_timeout)
                    if not access_block:
                        page.wait_for_load_state("domcontentloaded", timeout=args.timeout)
                        body_text, detected_count = wait_for_result_state(
                            page, config.result_count_patterns, args.results_timeout
                        )
                        access_block = detect_access_block(body_text, page.url)
                run.results_reported = detected_count or extract_result_count(
                    body_text, config.result_count_patterns
                )
                execution_error = detect_execution_error(body_text)
                run.status = "blocked" if access_block else ("failed" if execution_error else "searched")
                if access_block:
                    run.notes = f"Verificacion humana requerida: {access_block}"
                elif execution_error:
                    run.notes = f"La plataforma no ejecuto la consulta: {execution_error}"
                    if args.diagnose_count:
                        print_count_diagnostics(page)
                elif not run.results_reported:
                    run.notes = "Conteo no detectado automaticamente; verificar y completar el log."
                    if args.diagnose_count:
                        print_count_diagnostics(page)

                downloaded = None
                if args.auto_export and not access_block and not execution_error:
                    if args.database == "ieee":
                        downloaded = download_ieee_results(
                            page,
                            args.download_dir,
                            args.export_timeout,
                            args.database,
                            run,
                            args.auto_export_max,
                        )
                    elif args.database == "sciencedirect":
                        downloaded = download_sciencedirect_results(
                            page,
                            args.download_dir,
                            args.export_timeout,
                            args.database,
                            run,
                            args.auto_export_max,
                            args.auto_export_format,
                        )
                    else:
                        raise ValueError("--auto-export solo esta validado para IEEE Xplore y ScienceDirect")
                elif args.capture_export and not access_block and not execution_error:
                    downloaded = wait_for_supervised_download(
                        page, args.download_dir, args.export_timeout, args.database, run
                    )
                if downloaded is not None:
                    run.export_file = relative_to_root(downloaded)
                    run.export_sha256 = sha256(downloaded)
                    run.status = "exported"
                    range_start, range_end = (args.export_range.split("-", 1) + [""])[:2]
                    downloaded_at = datetime.now(timezone.utc)
                    export = ExportRun(
                        export_id=f"export_{downloaded_at.strftime('%Y%m%dT%H%M%S%fZ')}",
                        search_run_id=run.search_run_id,
                        part_number="1",
                        range_start=range_start,
                        range_end=range_end,
                        partition_filter=args.partition_filter,
                        format=downloaded.suffix.casefold().lstrip("."),
                        fields_exported=args.export_fields,
                        records_requested=args.records_requested or run.results_reported,
                        records_exported=args.records_exported or run.results_reported,
                        export_file=relative_to_root(downloaded),
                        file_name=downloaded.name,
                        file_size=str(downloaded.stat().st_size),
                        sha256=run.export_sha256,
                        downloaded_at_utc=downloaded_at.isoformat(),
                        status="downloaded",
                        notes=args.export_notes,
                    )
                    append_export_log(args.export_log, export)
                elif not args.no_review_pause and not args.auto_export and not execution_error:
                    input("Revise los resultados y pulse Enter para continuar...")
                append_log(args.log, run)
                print(f"{run.subquery_id or ('canonical' if run.query_version else 'consulta')}: {run.status} ({run.results_reported or 'sin conteo'})")
                if access_block or execution_error:
                    failures += 1
                    break
                completed += 1
            except Exception as exc:
                run.status = "failed"
                run.notes = f"{run.notes} {type(exc).__name__}: {exc}".strip()
                append_log(args.log, run)
                failures += 1
                if len(queries) == 1 or args.stop_on_error:
                    context.close()
                    raise
                print(f"{run.subquery_id or ('canonical' if run.query_version else 'consulta')}: failed: {exc}", file=sys.stderr)
        context.close()
    print(
        f"Lote registrado en {args.log}: {completed} completadas, "
        f"{failures} fallidas/bloqueadas, {len(queries) - attempted} no intentadas"
    )
    return 1 if failures else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", choices=("scopus", "ieee", "wos", "sciencedirect"))
    query = parser.add_mutually_exclusive_group(required=True)
    query.add_argument("--query")
    query.add_argument("--query-file", type=Path)
    query.add_argument("--canonical", action="store_true", help="Usa las consultas generadas de la estrategia seleccionada")
    parser.add_argument(
        "--strategy",
        choices=("v1.9", "v2.0-candidate", "v2.1-candidate", "v2.2-candidate"),
        default="v1.9",
    )
    parser.add_argument("--subquery", help="Identificador de subconsulta, obligatorio para registrar manualmente una de varias")
    parser.add_argument("--filters", default="", help="Filtros aplicados o previstos, para auditoria")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--log", type=Path, default=DEFAULT_LOG)
    parser.add_argument("--export-log", type=Path, default=DEFAULT_EXPORT_LOG)
    parser.add_argument("--profile-dir", type=Path, default=DEFAULT_PROFILES)
    parser.add_argument("--profile-name", help="Nombre de perfil persistente; permite compartir una sesión SSO")
    parser.add_argument("--download-dir", type=Path, default=DEFAULT_DOWNLOADS)
    parser.add_argument("--capture-export", action="store_true")
    parser.add_argument(
        "--auto-export",
        action="store_true",
        help="Exportacion oficial automatizada disponible para IEEE y ScienceDirect",
    )
    parser.add_argument("--auto-export-max", type=int, default=200)
    parser.add_argument("--auto-export-format", choices=("RIS", "BibTeX"), default="BibTeX")
    parser.add_argument("--export-range", default="", help="Rango solicitado, por ejemplo 1-1000")
    parser.add_argument("--partition-filter", default="", help="Particion estable aplicada al exporte")
    parser.add_argument("--export-fields", default="", help="Campos seleccionados en el dialogo oficial")
    parser.add_argument("--records-requested", default="")
    parser.add_argument("--records-exported", default="")
    parser.add_argument("--export-notes", default="")
    parser.add_argument("--acknowledge-terms", action="store_true")
    parser.add_argument("--validate-only", action="store_true")
    parser.add_argument("--record-manual-count", help="Registra un conteo confirmado manualmente sin abrir navegador")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--browser-channel", choices=("chromium", "chrome"), default="chromium")
    parser.add_argument("--system-browser", action="store_true", help="Abre Chrome normal y copia la ecuacion sin Playwright")
    parser.add_argument("--system-browser-executable", default="google-chrome")
    parser.add_argument("--manual-query-file", type=Path, default=ROOT / "search_automation" / "manual_query.txt")
    parser.add_argument("--no-login-pause", action="store_true")
    parser.add_argument("--no-review-pause", action="store_true")
    parser.add_argument("--wait-for-login", action="store_true")
    parser.add_argument("--manual-search", action="store_true", help="Rellena la ecuacion y espera que el usuario pulse Search")
    parser.add_argument("--timeout", type=int, default=60_000)
    parser.add_argument("--export-timeout", type=int, default=1_200_000)
    parser.add_argument("--results-wait", type=int, default=10_000)
    parser.add_argument(
        "--results-timeout",
        type=int,
        default=180_000,
        help="Espera máxima adicional para que aparezca conteo, error o bloqueo",
    )
    parser.add_argument("--diagnose-count", action="store_true")
    parser.add_argument("--login-wait", type=int, default=5_000)
    parser.add_argument("--login-timeout", type=int, default=600_000)
    parser.add_argument("--verification-timeout", type=int, default=600_000)
    parser.add_argument("--slow-mo", type=int, default=100)
    parser.add_argument("--stop-on-error", action="store_true")
    return parser


def main() -> int:
    try:
        return execute(build_parser().parse_args())
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
