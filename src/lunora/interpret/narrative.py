"""S4-4b/c: отбор ячеек → NarrativePlan по СОГЛАСОВАННОЙ структуре профиля → текст.

Структура разбора — не произвольная, а канон продукта (`docs/grillmax/spec/profile.md`,
`theme-matrix.md`, `agreement-rules.md`): **11 тем** (`TORDER`), в каждой — блоки школ
в фиксированном порядке (запад → веда → Ба-Цзы → нумерология), у каждой школы своя
«опора» (чем посчитано) и текст; школа без инструмента по теме названа явно (молчит);
согласие считается по СЕМЕЙСТВАМ доктрин (planetary=запад+веда, chinese=Ба-Цзы,
numerological=нумерология), не по сырому числу школ; сводного числа/процента нет.

Цепочка: `resolve_keys` (S4-4a) → ячейки таблиц → `NarrativeItem` по темам → план →
текст (LLM только формулирует из готовых ячеек; факты детерминированы ядром).

152-ФЗ: пакет собирается чистой функцией без ПДн; страж `llm/pii.py` fail-closed.
"""

from __future__ import annotations

from dataclasses import dataclass

from lunora.config import settings
from lunora.interpret.keys import resolve_keys
from lunora.interpret.tables import InterpretationTable, available_schools, load_table

# Школа → имя системы и семейство доктрин (agreement-rules §3).
_SCHOOL_RU: dict[str, str] = {
    "western": "Западная астрология",
    "vedic": "Ведическая астрология",
    "bazi": "Китайская астрология (Ба-Цзы)",
    "numerology": "Нумерология",
}
_SCHOOL_ORDER: tuple[str, ...] = ("western", "vedic", "bazi", "numerology")
_FAMILY: dict[str, str] = {
    "western": "planetary", "vedic": "planetary",
    "bazi": "chinese", "numerology": "numerological",
}

# 11 тем в каноническом порядке TORDER (theme-matrix.md, подписи TQ).
THEMES: tuple[tuple[str, str], ...] = (
    ("Характер и внутренний мир", "Кто вы, когда никто не смотрит"),
    ("Мышление и решения", "Как вы думаете и принимаете решения"),
    ("Отношения и любовь", "Почему с одними легко, а с другими нет"),
    ("Работа и карьера", "Что вам подходит, а что разрушает"),
    ("Таланты и способности", "Что даётся вам легче, чем другим"),
    ("Деньги и достаток", "Как вы зарабатываете, тратите и копите"),
    ("Энергия и здоровье", "Откуда берутся силы и куда уходят"),
    ("Семья и род", "Что связывает вас с близкими и родом"),
    ("Путь и предназначение", "Куда вы движетесь и зачем"),
    ("Периоды жизни", "Какой сейчас период и в чём его особенность"),
    ("Кризисы и переломы", "Как вы проходите трудные времена"),
)
_THEME_ORDER: tuple[str, ...] = tuple(t for t, _ in THEMES)


# Дом/бхава → тема (жизненная сфера) по theme-matrix.
_HOUSE_THEME: dict[int, str] = {
    1: "Характер и внутренний мир", 2: "Деньги и достаток",
    3: "Мышление и решения", 4: "Семья и род",
    5: "Таланты и способности", 6: "Энергия и здоровье",
    7: "Отношения и любовь", 8: "Кризисы и переломы",
    9: "Путь и предназначение", 10: "Работа и карьера",
    11: "Деньги и достаток", 12: "Кризисы и переломы",
}


_WEST_PLANET_SLUGS: frozenset[str] = frozenset({
    "sun", "moon", "mercury", "venus", "mars",
    "jupiter", "saturn", "uranus", "neptune", "pluto",
})


def _planet_theme(slug: str) -> str:
    return {
        "sun": "Характер и внутренний мир", "moon": "Характер и внутренний мир",
        "mercury": "Мышление и решения", "venus": "Отношения и любовь",
        "mars": "Энергия и здоровье", "jupiter": "Путь и предназначение",
        "saturn": "Работа и карьера", "uranus": "Таланты и способности",
        "neptune": "Путь и предназначение", "pluto": "Кризисы и переломы",
        "rahu": "Путь и предназначение", "ketu": "Путь и предназначение",
    }.get(slug, "Характер и внутренний мир")


def _theme_of(school: str, key: str) -> str:
    """Тема фактора по матрице theme-matrix (первый проход: по планете/фактору)."""
    p = key.split(".")

    def house_theme(n: str) -> str:
        return _HOUSE_THEME.get(int(n), "Характер и внутренний мир") if n.isdigit() else \
            "Характер и внутренний мир"

    if school == "western":
        # По знаку — тема по природе планеты; по дому/управителю — по сфере дома.
        if p[1] == "sign" and len(p) >= 3:
            return _planet_theme(p[2])
        if p[1] == "ruler" and len(p) >= 3:
            return house_theme(p[2])           # управитель дома N → сфера дома N
        if p[1] == "node":
            return house_theme(p[3]) if p[2] == "house" else "Путь и предназначение"
        if p[1] in ("asc", "aspect"):
            return "Характер и внутренний мир"
        if p[1] == "mc":
            return "Работа и карьера"
        if p[1] in _WEST_PLANET_SLUGS and len(p) >= 3:  # планета в доме → сфера дома
            return house_theme(p[2])
        return _planet_theme(p[1])
    if school == "vedic":
        if p[1] == "rasha" and len(p) >= 3:
            return _planet_theme(p[2])         # граха в раши → природа грахи
        if p[1] == "bhava" and len(p) >= 4:
            return house_theme(p[3])           # граха в бхаве → сфера бхавы
        if p[1] == "lord" and len(p) >= 3:
            return house_theme(p[2])           # управитель бхавы N → сфера бхавы N
        if p[1] in ("lagna", "nakshatra"):
            return "Характер и внутренний мир"
        if p[1] == "dasha":
            return "Периоды жизни"
        if p[1] == "yoga":
            return "Путь и предназначение"
    if school == "bazi":
        if p[1] in ("day_master", "dm_season", "day_pillar"):
            return "Характер и внутренний мир"
        god = p[2] if len(p) >= 3 else ""
        return {
            "direct_officer": "Работа и карьера", "seven_killings": "Работа и карьера",
            "direct_wealth": "Деньги и достаток", "indirect_wealth": "Деньги и достаток",
            "eating_god": "Таланты и способности", "hurting_officer": "Таланты и способности",
            "direct_resource": "Таланты и способности",
            "indirect_resource": "Таланты и способности",
            "friend": "Отношения и любовь", "rob_wealth": "Отношения и любовь",
        }.get(god, "Характер и внутренний мир")
    if school == "numerology":
        if p[1] in ("life_path", "maturity"):
            return "Путь и предназначение"
        if p[1] == "soul":
            return "Отношения и любовь"
        if p[1] in ("personality", "birthday"):
            return "Характер и внутренний мир"
        if p[1] == "expression":
            return "Таланты и способности"
        if p[1] == "pythagorean":
            digit = p[-1]
            return {
                "1": "Характер и внутренний мир", "2": "Энергия и здоровье",
                "3": "Таланты и способности", "4": "Энергия и здоровье",
                "5": "Характер и внутренний мир", "6": "Работа и карьера",
                "7": "Таланты и способности", "8": "Деньги и достаток",
                "9": "Таланты и способности",
            }.get(digit, "Таланты и способности")
    return "Характер и внутренний мир"


@dataclass(frozen=True, slots=True)
class NarrativeItem:
    """Одна выбранная ячейка (текст — из таблицы, не выдуман) в контексте карты."""

    school: str
    key: str
    factor: str
    text: str
    tone: str
    priority: int
    coverage: str
    placement: str  # «опора»: чем посчитано (знак/дом/число), без ПДн


@dataclass(frozen=True, slots=True)
class ThemeBlock:
    """Одна тема: блоки школ (по порядку) + молчащие школы + согласие по семействам."""

    title: str
    subtitle: str
    by_school: tuple[tuple[str, tuple[NarrativeItem, ...]], ...]  # школа → её ячейки
    silent: tuple[str, ...]  # школы, молчащие по теме (имена школ)
    speaking_families: tuple[str, ...]  # семейства, у которых есть голос
    agreement_label: str  # сводка по семействам (agreement-rules §3)


@dataclass(frozen=True, slots=True)
class NarrativePlan:
    items: tuple[NarrativeItem, ...]
    themes: tuple[ThemeBlock, ...]
    schools_present: tuple[str, ...]


def _agreement_label(n_families: int) -> str:
    # Сводка словом по числу говорящих семейств (не «N из N»): agreement-rules §3.
    return {
        0: "по этой теме систем нет",
        1: "об этом говорит одно направление",
        2: "два направления согласны",
        3: "все направления согласны",
    }[min(n_families, 3)]


def build_plan(
    chart_dict: dict, tables: dict[str, InterpretationTable] | None = None
) -> NarrativePlan:
    """Собрать план разбора по 11 темам (канон профиля). Детерминированно, без LLM."""
    if tables is None:
        tables = {s: load_table(s) for s in available_schools()}

    items: list[NarrativeItem] = []
    by_theme: dict[str, list[NarrativeItem]] = {t: [] for t in _THEME_ORDER}
    for fk in resolve_keys(chart_dict, tables):
        cell = tables[fk.school].by_key()[fk.key]
        it = NarrativeItem(
            school=fk.school, key=fk.key, factor=cell.factor, text=cell.text,
            tone=cell.tone, priority=int(cell.priority), coverage=cell.coverage,
            placement=fk.placement,
        )
        items.append(it)
        by_theme[_theme_of(fk.school, fk.key)].append(it)

    themes: list[ThemeBlock] = []
    for title, subtitle in THEMES:
        grp = by_theme[title]
        if not grp:
            # тему без единого посчитанного фактора не показываем (неполные данные → карточки нет)
            continue
        by_school: list[tuple[str, tuple[NarrativeItem, ...]]] = []
        speaking_families: set[str] = set()
        for s in _SCHOOL_ORDER:
            s_items = sorted(
                (it for it in grp if it.school == s),
                key=lambda it: (-it.priority, it.key),
            )
            if s_items:
                by_school.append((s, tuple(s_items)))
                speaking_families.add(_FAMILY[s])
        if not by_school:
            continue
        speaking_schools = {s for s, _ in by_school}
        silent = tuple(
            _SCHOOL_RU[s] for s in _SCHOOL_ORDER if s not in speaking_schools
        )
        fams = tuple(sorted(speaking_families))
        themes.append(ThemeBlock(
            title=title, subtitle=subtitle, by_school=tuple(by_school),
            silent=silent, speaking_families=fams,
            agreement_label=_agreement_label(len(fams)),
        ))

    schools_present = tuple(s for s in _SCHOOL_ORDER if any(it.school == s for it in items))
    return NarrativePlan(items=tuple(items), themes=tuple(themes), schools_present=schools_present)


DOCUMENT_SYSTEM_PROMPT = """Ты — Лунора, мудрый и тёплый астролог-рассказчик.

Тебе дан разбор карты человека, УЖЕ разложенный по темам и школам: по каждой теме —
готовые трактовки от тех систем, что имеют инструмент её считать. Твоя задача —
превратить это в живой читаемый разбор для пользователя, тема за темой.

Структура каждой темы (канон продукта, не меняй):
1. Заголовок темы и короткая подпись.
2. «Трактовка Луноры»: ведущая мысль + как это устроено в человеке + что может мешать;
   если системы по теме расходятся — подсекция «Где школы расходятся» (расхождение — это
   содержание и ценность, а не ошибка).
3. Под трактовкой — голоса школ: по каждой говорящей системе назови, чем она это видит
   (опора), и дай её трактовку своими словами.
4. Если какая-то система по теме молчит — скажи это честно одной строкой (у неё нет
   инструмента для такого вопроса; молчание — не возражение).
5. «Что с этим делать» — 2–3 бережных шага.

Правила голоса (строго):
- Только на «вы», никогда на «ты».
- Пол неизвестен: нейтральные «вы»-формы без рода. Никаких «вы родились/была/был».
- Только русский, кириллицей. Без латиницы и техжаргона (дома, аспекты, стволы — по смыслу).
- Ничего не выдумывай сверх данных трактовок. Без «предсказаний», «магии», «гарантий».
- Сводного балла/процента по теме не давай: меры школ несопоставимы.

Пиши полно и тепло, не сокращай искусственно. Формат — связный текст с заголовками тем."""


def _package_text(plan: NarrativePlan) -> str:
    lines: list[str] = [
        f"Посчитано систем: {len(plan.schools_present)}. "
        f"Тем с материалом: {len(plan.themes)}.\n"
    ]
    for tb in plan.themes:
        lines.append(f"\n# ТЕМА: {tb.title} — {tb.subtitle}")
        lines.append(f"(согласие: {tb.agreement_label})")
        for school, s_items in tb.by_school:
            lines.append(f"\n[{_SCHOOL_RU[school]}]")
            for it in s_items:
                lines.append(f"  · опора: {it.factor}\n    трактовка: {it.text}")
        if tb.silent:
            lines.append("молчат (нет инструмента по теме): " + ", ".join(tb.silent))
    lines.append("\nСобери живой разбор по темам в структуре выше.")
    return "\n".join(lines)


def build_document_package(plan: NarrativePlan) -> list[dict]:
    """Пакет для модели (чистая функция, офлайн-проверяемая, без ПДн)."""
    return [
        {"role": "system", "content": DOCUMENT_SYSTEM_PROMPT},
        {"role": "user", "content": _package_text(plan)},
    ]


async def render_document(plan: NarrativePlan, model: str | None = None) -> str:
    """Собрать живой документ по плану через модель документа (Opus по S3b)."""
    from lunora.llm.client import _call_llm  # локальный импорт: тесты плана без сети/httpx

    messages = build_document_package(plan)
    return await _call_llm(
        messages, model=model or settings.llm_model_document,
        max_tokens=settings.llm_max_tokens_document,
    )
