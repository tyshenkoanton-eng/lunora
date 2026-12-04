#!/usr/bin/env python3
"""
gen_tokens — единственный мост «токены → фронт» (ADR-003).

Читает канонический `docs/grillmax/tokens.json` и генерирует:
  - frontend/src/styles/tokens.css  — CSS-переменные (светлая/тёмная темы, моушен)
  - frontend/src/ui/tokens.ts        — константы для JS (цвета школ, пружины, длительности)

Эти два файла РУКАМИ НЕ ПРАВИТЬ — они перегенерируются (`make tokens`).
Сторож `tests/frontend/test_token_discipline.py` падает, если файлы разошлись
с источником или если в компонентах появился захардкоженный стиль.

Запуск:
  python scripts/frontend/gen_tokens.py           # записать файлы
  python scripts/frontend/gen_tokens.py --check    # 0 если синхронно, 1 если дрейф
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
TOKENS_JSON = ROOT / "docs" / "grillmax" / "tokens.json"
CSS_OUT = ROOT / "frontend" / "src" / "styles" / "tokens.css"
TS_OUT = ROOT / "frontend" / "src" / "ui" / "tokens.ts"

HEADER = (
    "СГЕНЕРИРОВАНО scripts/frontend/gen_tokens.py из docs/grillmax/tokens.json "
    "— руками не править (make tokens)."
)

# Семантические имена (semantic.light/dark) → имя CSS-переменной.
SEMANTIC_VARS = [
    "bg", "surface", "text", "text_soft", "accent", "on_accent",
    "accent_bg", "rule", "decor", "success", "error", "caution",
]
# Компонентные переменные ссылаются на семантические var() — тема наследуется сама.
SEMANTIC_REF = {
    "accent": "var(--color-accent)",
    "on_accent": "var(--color-on-accent)",
    "text": "var(--color-text)",
    "surface": "var(--color-surface)",
    "rule": "var(--color-rule)",
    "error": "var(--color-error)",
}
RADIUS_REF = {k: f"var(--radius-{k})" for k in ("sm", "md", "lg", "pill")}


def _var(name: str) -> str:
    return "--" + name.replace("_", "-")


def _ref_to_var(value: str) -> str:
    """Перевести ссылку токена вида {accent} / {radius.lg} в var(--...)."""
    inner = value.strip("{}")
    if inner.startswith("radius."):
        return RADIUS_REF[inner.split(".", 1)[1]]
    if inner in SEMANTIC_REF:
        return SEMANTIC_REF[inner]
    # запасной путь: {a.b} → --a-b
    return f"var({_var(inner.replace('.', '-'))})"


def render_css(t: dict) -> str:
    prim = t["primitive"]
    sem = t["semantic"]
    comp = t["component"]
    L: list[str] = [f"/* {HEADER} */", ""]

    # — Тема-независимые примитивы (root) —
    L.append(":root {")
    L.append("  /* отступы */")
    for k, v in prim["space"].items():
        L.append(f"  {_var('space-' + k)}: {v};")
    L.append("  /* радиусы */")
    for k, v in prim["radius"].items():
        L.append(f"  {_var('radius-' + k)}: {v};")
    L.append("  /* типографика */")
    L.append(f"  --type-base: {prim['type']['base']};")
    L.append(f"  --type-scale: {prim['type']['scale']};")
    # Шрифт: tokens.json даёт плейсхолдер «Lunera/system (от оператора)» —
    # до поставки шрифта оператором держим системный стек как запас.
    L.append("  --type-family: system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif;")
    L.append("  /* цвета школ (одинаковы в темах; всегда с подписью — color_not_alone) */")
    for k, v in prim["school"].items():
        L.append(f"  {_var('school-' + k)}: {v};")
    L.append("  /* моушен */")
    for k, v in prim["motion"]["duration"].items():
        L.append(f"  {_var('motion-duration-' + k)}: {v};")
    for k, v in prim["motion"]["ease"].items():
        L.append(f"  {_var('motion-ease-' + k)}: {v};")
    # — Компонентные переменные (наследуют тему через semantic var()) —
    L.append("  /* компоненты */")
    bp = comp["button_primary"]
    L.append(f"  --btn-primary-bg: {_ref_to_var(bp['bg'])};")
    L.append(f"  --btn-primary-fg: {_ref_to_var(bp['fg'])};")
    L.append(f"  --btn-primary-radius: {_ref_to_var(bp['radius'])};")
    bg_ = comp["button_ghost"]
    L.append(f"  --btn-ghost-bg: {bg_['bg']};")
    L.append(f"  --btn-ghost-fg: {_ref_to_var(bg_['fg'])};")
    L.append(f"  --btn-ghost-border: {_ref_to_var(bg_['border'])};")
    inp = comp["input"]
    L.append(f"  --input-bg: {_ref_to_var(inp['bg'])};")
    L.append(f"  --input-border: {_ref_to_var(inp['border'])};")
    L.append(f"  --input-error-border: {_ref_to_var(inp['error_border'])};")
    tst = comp["toast"]
    for k, v in tst.items():
        L.append(f"  {_var('toast-' + k)}: {v};")
    # — Светлая тема (значения по умолчанию) —
    L.append("  /* светлая тема (по умолчанию) */")
    for key in SEMANTIC_VARS:
        val = prim_ref(prim, sem["light"][key])
        L.append(f"  {_var('color-' + key)}: {val};")
    L.append("}")
    L.append("")

    # — Тёмная тема: явный data-theme и системная по prefers-color-scheme —
    dark_lines = [
        f"  {_var('color-' + key)}: {prim_ref(prim, sem['dark'][key])};"
        for key in SEMANTIC_VARS
    ]
    L.append(':root[data-theme="dark"] {')
    L.extend(dark_lines)
    L.append("}")
    L.append("")
    L.append("@media (prefers-color-scheme: dark) {")
    L.append('  :root:not([data-theme="light"]) {')
    L.extend("  " + ln for ln in dark_lines)
    L.append("  }")
    L.append("}")
    L.append("")
    return "\n".join(L) + "\n"


def prim_ref(prim: dict, value: str) -> str:
    """semantic.* ссылается на примитивы вида {mint.green} / {status.success} → hex."""
    inner = value.strip("{}")
    group, key = inner.split(".", 1)
    return prim[group][key]


def render_ts(t: dict) -> str:
    prim = t["primitive"]
    school = prim["school"]
    motion = prim["motion"]
    dur = motion["duration"]
    spring = motion["spring"]

    def bounce(damping: float) -> float:
        # Apple: damping 1.0 → без overshoot (bounce 0); 0.8 → лёгкий bounce 0.2.
        return round(1.0 - damping, 3)

    def secs(v: str) -> float:
        return float(v.rstrip("s"))

    L: list[str] = [f"// {HEADER}", ""]
    L.append("export const SCHOOL_COLORS = {")
    for k, v in school.items():
        L.append(f"  {k}: '{v}',")
    L.append("} as const")
    L.append("")
    L.append("export type SchoolId = keyof typeof SCHOOL_COLORS")
    L.append("")
    L.append("// Длительности (секунды), зеркало --motion-duration-* из tokens.css.")
    L.append("export const DURATION = {")
    for k, v in dur.items():
        L.append(f"  {k}: {secs(v)},")
    L.append("} as const")
    L.append("")
    L.append("// Пружины для Framer Motion. damping/response — язык Apple (WWDC 2018),")
    L.append("// bounce = 1 - damping, duration = response. Критически задемпфированы")
    L.append("// по умолчанию (bounce 0); bounce только там, где был импульс жеста.")
    L.append("export const SPRING = {")
    for name, p in spring.items():
        L.append(
            f"  {name}: {{ type: 'spring' as const, bounce: {bounce(p['damping'])}, "
            f"duration: {p['response']} }},"
        )
    L.append("} as const")
    L.append("")
    return "\n".join(L) + "\n"


def build() -> tuple[str, str]:
    t = json.loads(TOKENS_JSON.read_text(encoding="utf-8"))
    return render_css(t), render_ts(t)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="только проверить синхронность")
    args = ap.parse_args()

    css, ts = build()
    if args.check:
        drift = []
        for path, want in ((CSS_OUT, css), (TS_OUT, ts)):
            have = path.read_text(encoding="utf-8") if path.exists() else None
            if have != want:
                drift.append(str(path.relative_to(ROOT)))
        if drift:
            sys.stderr.write(
                "gen_tokens --check: дрейф, перегенерируйте (make tokens): "
                + ", ".join(drift) + "\n"
            )
            return 1
        return 0

    CSS_OUT.parent.mkdir(parents=True, exist_ok=True)
    TS_OUT.parent.mkdir(parents=True, exist_ok=True)
    CSS_OUT.write_text(css, encoding="utf-8")
    TS_OUT.write_text(ts, encoding="utf-8")
    print(f"записано: {CSS_OUT.relative_to(ROOT)}, {TS_OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
