"""G17-S4-4b/c: NarrativePlan + пакет документа.

Тесты раньше кода. Проверяем детерминированный план (без LLM) и что ПАКЕТ документа
собирается чистой функцией, не содержит ПДн (страж `guard_package` fail-closed) и
говорит только по-русски.
"""

from lunora.interpret.narrative import (
    DOMAINS_ORDER,
    build_document_package,
    build_plan,
)
from lunora.interpret.tables import available_schools, load_table
from lunora.llm.pii import find_pii, guard_package
from tests.test_interpret_keys_s4_4 import CHART

_TABLES = {s: load_table(s) for s in available_schools()}


def test_plan_items_come_from_tables():
    plan = build_plan(CHART, _TABLES)
    assert plan.items, "план пуст"
    for it in plan.items:
        cell = _TABLES[it.school].by_key()[it.key]
        assert it.text == cell.text  # текст строго из таблицы, не выдуман
        assert it.domain in DOMAINS_ORDER


def test_plan_groups_and_orders_deterministically():
    a = build_plan(CHART, _TABLES)
    b = build_plan(CHART, _TABLES)
    assert [it.key for it in a.items] == [it.key for it in b.items]
    # домены идут в каноническом порядке
    order = [d for d, _ in a.domains]
    assert order == [d for d in DOMAINS_ORDER if d in order]
    # внутри домена приоритет не возрастает
    for _dom, grp in a.domains:
        pr = [it.priority for it in grp]
        assert pr == sorted(pr, reverse=True)


def test_cross_school_notes_for_multi_school_domains():
    plan = build_plan(CHART, _TABLES)
    assert len(plan.schools_present) == 4
    # есть хотя бы один домен, где сходятся ≥2 школ
    assert plan.cross_school, "ожидали точки разговора школ"


def test_document_package_is_pii_safe_and_russian():
    plan = build_plan(CHART, _TABLES)
    pkg = build_document_package(plan)
    # страж ПДн не должен сработать (152-ФЗ): иначе бросит PiiInPackageError
    guard_package(pkg)
    # и прямая проверка: в пользовательской части нет форм ПДн
    user = next(m["content"] for m in pkg if m["role"] == "user")
    assert not find_pii(user), find_pii(user)
    assert "## " in user  # темы присутствуют


def test_document_package_has_no_name_or_sex_anchors():
    plan = build_plan(CHART, _TABLES)
    user = next(m["content"] for m in build_document_package(plan) if m["role"] == "user")
    # пол/имя не должны попадать в пакет (тексты обобщённые на «вы»)
    for banned in ("Тест", "мужчина", "женщина", "пол:"):
        assert banned not in user, banned
