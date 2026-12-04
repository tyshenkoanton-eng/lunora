"""G17-S4-4b/c: NarrativePlan по согласованной структуре профиля (11 тем) + пакет.

Тесты раньше кода. Проверяем детерминированный план по темам (без LLM), блоки школ
в фиксированном порядке, явные молчащие школы, согласие по семействам, и что ПАКЕТ
документа без ПДн (страж `guard_package`) и только по-русски.
"""

from lunora.interpret.narrative import (
    THEMES,
    build_document_package,
    build_plan,
)
from lunora.interpret.tables import available_schools, load_table
from lunora.llm.pii import find_pii, guard_package
from tests.test_interpret_keys_s4_4 import CHART

_TABLES = {s: load_table(s) for s in available_schools()}
_THEME_TITLES = [t for t, _ in THEMES]


def test_plan_groups_into_canonical_themes():
    plan = build_plan(CHART, _TABLES)
    assert plan.themes, "нет ни одной темы с материалом"
    titles = [tb.title for tb in plan.themes]
    # темы идут в каноническом порядке TORDER и только из утверждённого списка
    assert titles == [t for t in _THEME_TITLES if t in titles]
    for tb in plan.themes:
        assert tb.title in _THEME_TITLES


def test_theme_blocks_school_order_and_text_from_tables():
    order = {"western": 0, "vedic": 1, "bazi": 2, "numerology": 3}
    for tb in build_plan(CHART, _TABLES).themes:
        schools = [s for s, _ in tb.by_school]
        assert schools == sorted(schools, key=lambda s: order[s])  # фикс. порядок школ
        for _s, s_items in tb.by_school:
            for it in s_items:
                assert it.text == _TABLES[it.school].by_key()[it.key].text  # не выдумано


def test_silent_schools_named_and_agreement_by_families():
    for tb in build_plan(CHART, _TABLES).themes:
        speaking = {s for s, _ in tb.by_school}
        # каждая не-говорящая школа названа явно как молчащая
        assert len(tb.silent) == 4 - len(speaking)
        # согласие — по семействам (максимум три), не по числу школ
        assert 1 <= len(tb.speaking_families) <= 3
        assert tb.agreement_label in (
            "об этом говорит одно направление",
            "два направления согласны",
            "все направления согласны",
        )


def test_deterministic():
    a = build_plan(CHART, _TABLES)
    b = build_plan(CHART, _TABLES)
    assert [(tb.title, [s for s, _ in tb.by_school]) for tb in a.themes] == \
           [(tb.title, [s for s, _ in tb.by_school]) for tb in b.themes]


def test_document_package_is_pii_safe_and_russian():
    plan = build_plan(CHART, _TABLES)
    pkg = build_document_package(plan)
    guard_package(pkg)  # бросит PiiInPackageError при ПДн
    user = next(m["content"] for m in pkg if m["role"] == "user")
    assert not find_pii(user), find_pii(user)
    assert "# ТЕМА:" in user
    for banned in ("Тыщенко", "Антон", "мужчина", "женщина"):
        assert banned not in user, banned
