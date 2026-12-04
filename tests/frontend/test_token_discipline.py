"""
Сторож ADR-003 (token-driven frontend).

Два требования:
  1. Сгенерированные токены (tokens.css, tokens.ts) синхронны с источником
     docs/grillmax/tokens.json — руками их не правят.
  2. В дизайн-системе frontend/src/ui/ нет захардкоженных стилей: ни hex/rgb
     цветов, ни пиксельных размеров (кроме волосяных 1px/2px — граница и
     focus-ring, это не токенизируемая шкала отступов). Всё — через var(--...).

Покрытие сторожа пока ограничено frontend/src/ui/ (новая дизайн-система).
Экраны-наследники (frontend/src/screens, components) переписываются в S5-3+,
тогда сторож расширяется на них.
"""
from __future__ import annotations

import pathlib
import re
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
UI_DIR = ROOT / "frontend" / "src" / "ui"
# Экраны, уже переписанные на токены (растёт по мере S5-3+). Экраны-наследники в
# frontend/src/screens/ сюда ещё не входят — они переписываются в следующих под-слайсах.
SCANNED_DIRS = (UI_DIR, ROOT / "frontend" / "src" / "views")
GEN = ROOT / "scripts" / "frontend" / "gen_tokens.py"

# Генерируются из tokens.json → не сканируем на хардкод (в них и живут значения).
GENERATED = {"tokens.ts", "tokens.css"}

HEX_RE = re.compile(r"#[0-9a-fA-F]{3,8}\b")
RGB_RE = re.compile(r"\brgba?\s*\(")
PX_RE = re.compile(r"\b\d+(?:\.\d+)?px\b")
PX_ALLOWED = {"1px", "2px"}  # волосяная граница и focus-ring — не шкала отступов


def _ui_sources() -> list[pathlib.Path]:
    files: list[pathlib.Path] = []
    for d in SCANNED_DIRS:
        if not d.is_dir():
            continue
        for ext in ("*.ts", "*.tsx", "*.css"):
            files.extend(d.rglob(ext))
    return [f for f in files if f.name not in GENERATED]


def test_generated_tokens_in_sync() -> None:
    """tokens.css/tokens.ts не разошлись с docs/grillmax/tokens.json."""
    res = subprocess.run(
        [sys.executable, str(GEN), "--check"],
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0, res.stderr or res.stdout


def test_no_hardcoded_styles_in_ui() -> None:
    """В дизайн-системе ui/ нет захардкоженных цветов и размеров."""
    assert UI_DIR.is_dir(), f"нет каталога {UI_DIR}"
    violations: list[str] = []
    for f in _ui_sources():
        rel = f.relative_to(ROOT)
        for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if HEX_RE.search(line):
                violations.append(f"{rel}:{n}: hex-цвет — замени на var(--color-*)")
            if RGB_RE.search(line):
                violations.append(f"{rel}:{n}: rgb()/rgba() — замени на токен")
            bad_px = [
                m.group(0) for m in PX_RE.finditer(line) if m.group(0) not in PX_ALLOWED
            ]
            if bad_px:
                violations.append(
                    f"{rel}:{n}: пиксели {bad_px} — замени на var(--space-*)/var(--radius-*)"
                )
    assert not violations, "захардкоженные стили в ui/:\n" + "\n".join(violations)


def test_ui_dir_has_components() -> None:
    """Защита от пустого прохода: в ui/ действительно есть компоненты."""
    assert _ui_sources(), "frontend/src/ui/ пуст — сторож бы прошёл вхолостую"


@pytest.mark.parametrize("name", sorted(GENERATED))
def test_generated_files_exist(name: str) -> None:
    if name.endswith(".css"):
        target = ROOT / "frontend" / "src" / "styles" / name
    else:
        target = UI_DIR / name
    assert target.exists(), f"нет сгенерированного {target} — прогони make tokens"
