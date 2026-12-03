"""Таблицы интерпретаций (слой Claim, S4-3).

Отдельная таблица на школу в `data/interpretations/<школа>.json`. Каждая ячейка — ключ
фактора, наша ОРИГИНАЛЬНАЯ формулировка (`text`, на «вы», нейтрально по роду, только
русский), тон, приоритет, статус и провенанс (`references`).

Красные линии (152-ФЗ + авторское право, см. AGENTS.md):
- в репозитории — только алгоритм + провенанс (автор/источник/корзина), БЕЗ дословного
  текста источников (ни free, ни paid, ни grey); рабочая база дословных цитат живёт отдельно;
- `text` — синтез, не копипаст; латиницы в нём нет (только русский);
- ПДн (имя/пол) в тексты трактовок не входят — тексты обобщённые, не персональные.

Сторож контракта — `tests/test_interpretation_tables.py`.
"""

from __future__ import annotations

import json
import pathlib
from dataclasses import dataclass

SCHOOLS = ("bazi", "numerology", "western", "vedic")
BUCKETS = frozenset({"free", "paid", "grey"})
STATUSES = frozenset({"draft", "review", "approved"})
COVERAGES = frozenset({"ok", "low_coverage"})
# ровно эти ключи у записи провенанса — поля под дословный текст источника НЕ предусмотрены
REFERENCE_KEYS = frozenset({"author", "source", "bucket"})

_REPO_DIR = pathlib.Path(__file__).resolve().parents[3] / "data" / "interpretations"


@dataclass(frozen=True, slots=True)
class Reference:
    """Провенанс одного голоса. Только метаданные — без дословного текста источника."""

    author: str
    source: str
    bucket: str  # free | paid | grey


@dataclass(frozen=True, slots=True)
class InterpretationCell:
    key: str
    factor: str
    slice: str
    text: str  # наша формулировка на «вы», нейтрально по роду, только русский
    tone: str
    priority: int
    status: str
    coverage: str
    references: tuple[Reference, ...]
    history: tuple[dict, ...] = ()


@dataclass(frozen=True, slots=True)
class InterpretationTable:
    schema_version: str
    school: str
    cells: tuple[InterpretationCell, ...]

    def by_key(self) -> dict[str, InterpretationCell]:
        return {c.key: c for c in self.cells}


def table_path(school: str) -> pathlib.Path:
    return _REPO_DIR / f"{school}.json"


def load_raw(school: str) -> dict:
    return json.loads(table_path(school).read_text(encoding="utf-8"))


def load_table(school: str) -> InterpretationTable:
    """Загрузить таблицу школы. Бросает KeyError/TypeError при нарушении схемы — сторож
    ловит это раньше, в тесте; рантайм же получает уже валидную таблицу."""
    raw = load_raw(school)
    cells = tuple(
        InterpretationCell(
            key=c["key"], factor=c["factor"], slice=c["slice"], text=c["text"],
            tone=c["tone"], priority=int(c["priority"]), status=c["status"],
            coverage=c["coverage"],
            references=tuple(
                Reference(author=r["author"], source=r["source"], bucket=r["bucket"])
                for r in c["references"]
            ),
            history=tuple(c.get("history", ())),
        )
        for c in raw["cells"]
    )
    return InterpretationTable(
        schema_version=raw["schema_version"], school=raw["school"], cells=cells
    )


def available_schools() -> tuple[str, ...]:
    """Школы, для которых уже есть файл таблицы (наполнение идёт по школам, S4-3)."""
    return tuple(s for s in SCHOOLS if table_path(s).is_file())
