"""Ejecuta tesauros.ipynb y exporta sus celdas y salidas a Markdown."""

from __future__ import annotations

import io
import json
import os
from contextlib import redirect_stdout
from pathlib import Path

from thesaurus_builder import write_generated_docs


ROOT = Path(__file__).resolve().parent
NOTEBOOK = ROOT / "tesauros.ipynb"
OUTPUT = ROOT / "metodologia_busqueda" / "tesauros_ejecutado.md"
GENERATED_DOCS = ROOT / "metodologia_busqueda" / "ecuaciones_generadas"


def execute_and_render(notebook_path: Path = NOTEBOOK) -> str:
    notebook = json.loads(notebook_path.read_text(encoding="utf-8"))
    namespace = {"__name__": "__notebook__"}
    sections: list[str] = [
        "<!-- Salida ejecutada de tesauros.ipynb; no editar manualmente. -->\n",
    ]

    previous_cwd = Path.cwd()
    os.chdir(notebook_path.parent)
    try:
        for index, cell in enumerate(notebook["cells"]):
            source = "".join(cell.get("source", []))
            if cell["cell_type"] == "markdown":
                sections.append(source.rstrip() + "\n")
                continue
            if cell["cell_type"] != "code":
                continue

            sections.append(f"```python\n{source.rstrip()}\n```\n")
            output = io.StringIO()
            try:
                with redirect_stdout(output):
                    exec(compile(source, f"{notebook_path.name}:cell-{index}", "exec"), namespace)
            except Exception as exc:
                raise RuntimeError(f"Falló la celda {index} ({cell.get('id', 'sin-id')}): {exc}") from exc
            text = output.getvalue().rstrip()
            if text:
                sections.append(f"**Salida**\n\n```text\n{text}\n```\n")
    finally:
        os.chdir(previous_cwd)
    return "\n".join(sections).rstrip() + "\n"


def main() -> int:
    rendered = execute_and_render()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(rendered, encoding="utf-8")

    stale = write_generated_docs(GENERATED_DOCS, check=True)
    if stale:
        raise RuntimeError("Documentación desactualizada después de ejecutar el notebook: " + ", ".join(stale))
    print(f"Notebook ejecutado y exportado a {OUTPUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
