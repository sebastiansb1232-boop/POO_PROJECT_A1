"""Genera docs/OOP.md a partir del propio código (nunca queda desactualizado).

    py scripts/oop_map.py
"""
from __future__ import annotations

from pathlib import Path

from gaitguard.introspection import ArchitectureInspector


def tree_lines(node: dict, depth: int = 0) -> list[str]:
    abstract = f" — abstractos: {', '.join(node['abstract_methods'])}" if node["abstract_methods"] else ""
    lines = [f"{'  ' * depth}- `{node['name']}` ({node['kind']}){abstract}"]
    for child in node["children"]:
        lines += tree_lines(child, depth + 1)
    return lines


def main() -> None:
    report = ArchitectureInspector().report()
    s = report["stats"]
    out = [
        "# Mapa de POO de GaitGuard",
        "",
        "_Generado con `py scripts/oop_map.py`: cada referencia se resolvió contra el código real._",
        "",
        f"**{s['classes']} clases** en {s['modules']} módulos y {s['lines']:,} líneas: "
        f"{s['abstract']} abstractas, {s['dataclasses']} dataclasses, {s['enums']} enums, {s['mixins']} con mixin.",
        "",
        "## Conceptos de POO y dónde verlos",
        "",
    ]
    for c in report["concepts"]:
        out += [f"### {c['name']}", c["idea"], ""]
        out += [f"- `{r['ref']}` — `src/gaitguard/{r['file']}`" for r in c["refs"]] + [""]
    out += ["## Patrones de diseño", ""]
    for p in report["patterns"]:
        out += [f"### {p['name']}", p["purpose"], ""]
        out += [f"- `{r['ref']}` — `src/gaitguard/{r['file']}`" for r in p["refs"]] + [""]
    out += ["## Plugins registrados", ""]
    for reg in report["registries"]:
        out.append(f"- **{reg['kind']}**: " + ", ".join(f"`{p['name']}` → `{p['class']}`" for p in reg["plugins"]))
    out += ["", "## Jerarquías de herencia", ""]
    for tree in report["trees"]:
        out += tree_lines(tree) + [""]
    target = Path(__file__).resolve().parents[1] / "docs" / "OOP.md"
    target.write_text("\n".join(out), encoding="utf-8")
    print(f"escrito {target}")


if __name__ == "__main__":
    main()
