"""S4-3: сторож таблиц интерпретаций (слой Claim).

Проверяет контракт таблиц `data/interpretations/<школа>.json`, не сам текст:
- схема (обязательные поля, типы, допустимые значения корзины/статуса/покрытия);
- **провенанс — только метаданные**: у записи `references` ровно ключи
  {author, source, bucket}, а у ячейки — только разрешённые ключи, поэтому дословный
  текст источника (free/paid/grey) в репозитории хранить негде (авторское право);
- `text` — только русский (без латиницы), непустой (152-ФЗ: тексты обобщённые, не ПДн);
- ключи уникальны и начинаются с имени школы;
- `load_table` разбирает файл без потерь.

Наполнение идёт по школам (S4-3), поэтому проверяются только уже существующие таблицы.
"""

import re

import pytest

from lunora.interpret import tables

_LATIN = re.compile(r"[A-Za-z]")
_ALLOWED_CELL_KEYS = frozenset(
    {"key", "factor", "slice", "text", "tone", "priority", "status", "coverage",
     "references", "history"}
)

SCHOOLS = tables.available_schools()


def test_at_least_one_table_exists():
    # S4-3 начат — должна быть хотя бы одна школа (иначе сторож бессмысленно «зелёный»)
    assert SCHOOLS, "нет ни одной таблицы интерпретаций в data/interpretations/"


@pytest.mark.parametrize("school", SCHOOLS)
def test_raw_cells_have_only_allowed_keys(school):
    # ключевая защита авторских прав: у ячейки нет поля под дословный текст источника
    # (например, просочившихся из базы `quotes`/`draft_ru`/`theses`)
    raw = tables.load_raw(school)
    assert raw["school"] == school
    for c in raw["cells"]:
        extra = set(c) - _ALLOWED_CELL_KEYS
        assert not extra, (c.get("key"), extra)
        for r in c["references"]:
            assert set(r) == tables.REFERENCE_KEYS, (c["key"], set(r))


@pytest.mark.parametrize("school", SCHOOLS)
def test_schema_and_values(school):
    t = tables.load_table(school)
    assert t.cells, school
    seen = set()
    for c in t.cells:
        assert c.key.startswith(f"{school}."), c.key
        assert c.key not in seen, f"дубль ключа {c.key}"
        seen.add(c.key)
        assert c.factor and c.slice and c.text and c.tone
        assert isinstance(c.priority, int)
        assert c.status in tables.STATUSES, c.status
        assert c.coverage in tables.COVERAGES, c.coverage
        assert c.references, f"{c.key}: нет провенанса"
        for r in c.references:
            assert r.author and r.source
            assert r.bucket in tables.BUCKETS, (c.key, r.bucket)


@pytest.mark.parametrize("school", SCHOOLS)
def test_text_is_russian_without_latin(school):
    # голос проекта: только русский без латиницы (AGENTS.md)
    for c in tables.load_table(school).cells:
        m = _LATIN.search(c.text)
        if m is not None:
            ctx = c.text[max(0, m.start() - 15):m.end() + 15]
            raise AssertionError(f"{c.key}: латиница в тексте: …{ctx}…")


@pytest.mark.parametrize("school", SCHOOLS)
def test_every_cell_has_independent_provenance_unless_low_coverage(school):
    # coverage=ok обещает ≥2 независимых источника; проверяем, что провенанс это отражает
    for c in tables.load_table(school).cells:
        if c.coverage == "ok":
            assert len({(r.author, r.source) for r in c.references}) >= 2, c.key
