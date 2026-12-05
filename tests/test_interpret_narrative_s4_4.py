"""G17-S4-4b/c: NarrativePlan по согласованной структуре профиля (11 тем) + пакет.

Тесты раньше кода. Проверяем детерминированный план по темам (без LLM), блоки школ
в фиксированном порядке, явные молчащие школы, согласие по семействам, и что ПАКЕТ
документа без ПДн (страж `guard_package`) и только по-русски.
"""

import re

from lunora.interpret.narrative import (
    SILENT_NOTE,
    THEME_SLUGS,
    THEMES,
    build_artifacts,
    build_document_package,
    build_plan,
    build_theme_package,
    find_theme,
    is_medical_theme,
    parse_theme_response,
    slug_for_title,
    theme_digest,
    title_for_slug,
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


def test_artifacts_present_per_school_and_square_rendered():
    # Канон Антона: у каждой школы виден свой артефакт (чертёж).
    arts = dict(build_artifacts(CHART))
    assert "numerology" in arts and "western" in arts and "vedic" in arts
    num = "\n".join(arts["numerology"])
    assert "Квадрат Пифагора" in num
    assert "Число жизненного пути" in num
    # клетка «1» встречается 3 раза в фикстуре → в квадрате стоит «111», не прочерк
    assert "111" in num
    west = "\n".join(arts["western"])
    assert "Асцендент" in west and "Солнце" in west


def test_package_has_separate_calc_section_and_no_calc_in_theme_voices():
    # «Как это посчитано» — отдельным разделом в конце; в темах — только смысл.
    user = next(
        m["content"] for m in build_document_package(build_plan(CHART, _TABLES))
        if m["role"] == "user"
    )
    assert "ЧАСТЬ А. ТЕМЫ" in user
    assert "ЧАСТЬ Б. КАК ЭТО ПОСЧИТАНО" in user
    assert user.index("ЧАСТЬ А") < user.index("ЧАСТЬ Б")  # темы раньше техники
    # опора-метка «дом/бхава/столп» не течёт в блок голосов школ части А
    part_a = user[user.index("ЧАСТЬ А"):user.index("ЧАСТЬ Б")]
    assert "чертёж" not in part_a


def test_artifacts_cyrillic_only():
    for _school, lines in build_artifacts(CHART):
        for ln in lines:
            # только кириллица, цифры и пунктуация — без латиницы
            assert not re.search(r"[A-Za-z]", ln), ln


def test_theme_carries_th1_subsection_heading():
    # Прототип: у «Трактовки Луноры» первая подсекция названа по теме (TH1).
    for tb in build_plan(CHART, _TABLES).themes:
        assert tb.th1 and isinstance(tb.th1, str)
    titles = {tb.title: tb.th1 for tb in build_plan(CHART, _TABLES).themes}
    if "Характер и внутренний мир" in titles:
        assert titles["Характер и внутренний мир"] == "Как вы устроены"


def test_package_feeds_th1_and_exact_silent_wording():
    plan = build_plan(CHART, _TABLES)
    user = next(m["content"] for m in build_document_package(plan) if m["role"] == "user")
    # заголовок подсекции даётся модели
    assert "«Что мешает»" in user
    assert any(tb.th1 in user for tb in plan.themes)
    # молчащая школа — ровно формулировкой прототипа
    if any(tb.silent for tb in plan.themes):
        assert SILENT_NOTE in user
    # школа Ба-Цзы названа коротко, как в прототипе (SCH_NAME)
    assert "Китайская астрология" not in user


# ── S5-6: экран темы (один блок темы для фронта themeScreen) ───────────────────


def test_theme_slugs_cover_all_eleven_themes_in_order():
    # слаги фронта (TORDER) ↔ канонические заголовки THEMES, один в один по порядку.
    assert [t for _, t in THEME_SLUGS] == [t for t, _ in THEMES]
    assert title_for_slug("tCharacter") == "Характер и внутренний мир"
    assert title_for_slug("tCrisis") == "Кризисы и переломы"
    assert title_for_slug("tNope") is None
    for slug, title in THEME_SLUGS:
        assert slug_for_title(title) == slug


def test_find_theme_returns_requested_block():
    plan = build_plan(CHART, _TABLES)
    title = plan.themes[0].title
    assert find_theme(plan, title) is plan.themes[0]
    assert find_theme(plan, "нет такой темы") is None


def test_theme_digest_from_cell_and_bounded():
    plan = build_plan(CHART, _TABLES)
    for tb in plan.themes:
        for _school, items in tb.by_school:
            d = theme_digest(items)
            assert d  # голос школы непустой
            # выжимка берётся из текста ведущей ячейки, не выдумывается
            assert d[:20] in " ".join(items[0].text.split())
            assert len(d) <= 320


def test_theme_digest_cuts_on_sentence_boundary():
    long = "Первое предложение. " * 30
    from lunora.interpret.narrative import NarrativeItem

    it = NarrativeItem(
        school="western", key="western.sun.1", factor="Солнце",
        text=long, tone="warm", priority=5, coverage="ok", placement="знак",
    )
    d = theme_digest((it,), limit=100)
    assert d.endswith(".") and len(d) <= 100


def test_is_medical_theme_only_energy():
    assert is_medical_theme("Энергия и здоровье")
    assert not is_medical_theme("Характер и внутренний мир")


def test_parse_theme_response_fail_closed():
    assert parse_theme_response("")["woven"] is False
    assert parse_theme_response("не json")["woven"] is False
    assert parse_theme_response("{}")["woven"] is False  # пустой свод → не woven
    ok = parse_theme_response(
        '```json\n{"lead":"Вы собранны.","how":"Как.","hinders":"Что мешает.",'
        '"diverge":"","todo":["Шаг один","Шаг два","Шаг три","лишний"]}\n```'
    )
    assert ok["woven"] is True
    assert ok["lead"] == "Вы собранны."
    assert ok["todo"] == ["Шаг один", "Шаг два", "Шаг три"]  # не больше трёх


def test_theme_package_is_russian_and_pii_safe():
    plan = build_plan(CHART, _TABLES)
    tb = plan.themes[0]
    pkg = build_theme_package(tb)
    user = next(m["content"] for m in pkg if m["role"] == "user")
    assert tb.title in user
    assert tb.th1 in user
    # просим строгий JSON, на «вы», без техники
    sys_msg = next(m["content"] for m in pkg if m["role"] == "system")
    assert "JSON" in sys_msg
    guard_package(pkg)  # fail-closed: без ПДн
