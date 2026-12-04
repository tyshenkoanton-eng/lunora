"""S4-4b/c: отбор ячеек → NarrativePlan → живой документ через LLM.

Цепочка: `resolve_keys` (S4-4a) даёт применимые ключи → здесь поднимаем ячейки
таблиц в `NarrativeItem`, группируем по доменам жизни, помечаем точки разговора
школ (NarrativePlan), затем собираем пакет для модели и получаем связный документ.

LLM только ФОРМУЛИРУЕТ из готовых ячеек — факты и смыслы детерминированы ядром.

152-ФЗ: пакет документа собирается чистой функцией (офлайн-проверяемой) и несёт
ТОЛЬКО тексты ячеек + обобщённые факторы (знак/дом/число) — без имени/пола/даты/места.
Перед сетью пакет проходит тот же страж `llm/pii.py` (`guard_package`, fail-closed).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from lunora.config import settings
from lunora.interpret.keys import resolve_keys
from lunora.interpret.tables import InterpretationTable, available_schools, load_table

# Школа → человекочитаемое имя системы (для пакета, без техжаргона).
_SCHOOL_RU: dict[str, str] = {
    "western": "Западная астрология",
    "vedic": "Ведическая астрология",
    "bazi": "Китайская астрология (Ба-Цзы)",
    "numerology": "Нумерология",
}

# Порядок доменов жизни в документе.
DOMAINS_ORDER: tuple[str, ...] = (
    "Личность и характер",
    "Эмоции и внутренний мир",
    "Мышление и общение",
    "Отношения и ценности",
    "Энергия и воля",
    "Работа, ресурсы и дело",
    "Рост, зрелость и глубина",
    "Путь и предназначение",
    "Особые сочетания",
    "Текущий период",
    "Общий портрет",
)

# Слаг грахи/планеты → домен (общий для запада и веды).
_PLANET_DOMAIN: dict[str, str] = {
    "sun": "Личность и характер", "moon": "Эмоции и внутренний мир",
    "mercury": "Мышление и общение", "venus": "Отношения и ценности",
    "mars": "Энергия и воля", "jupiter": "Рост, зрелость и глубина",
    "saturn": "Рост, зрелость и глубина", "uranus": "Рост, зрелость и глубина",
    "neptune": "Рост, зрелость и глубина", "pluto": "Рост, зрелость и глубина",
    "rahu": "Путь и предназначение", "ketu": "Путь и предназначение",
}

# Десять богов Ба-Цзы → домен.
_TEN_GOD_DOMAIN: dict[str, str] = {
    "direct_wealth": "Работа, ресурсы и дело", "indirect_wealth": "Работа, ресурсы и дело",
    "direct_officer": "Работа, ресурсы и дело", "seven_killings": "Работа, ресурсы и дело",
    "direct_resource": "Рост, зрелость и глубина", "indirect_resource": "Рост, зрелость и глубина",
    "eating_god": "Мышление и общение", "hurting_officer": "Мышление и общение",
    "friend": "Отношения и ценности", "rob_wealth": "Отношения и ценности",
}


@dataclass(frozen=True, slots=True)
class NarrativeItem:
    """Одна выбранная ячейка в контексте карты (текст — из таблицы, не выдуман)."""

    school: str
    key: str
    factor: str
    text: str
    tone: str
    priority: int
    coverage: str
    placement: str
    domain: str


@dataclass(frozen=True, slots=True)
class NarrativePlan:
    """План разбора: элементы по доменам + точки разговора школ."""

    items: tuple[NarrativeItem, ...]
    domains: tuple[tuple[str, tuple[NarrativeItem, ...]], ...]
    cross_school: tuple[str, ...] = ()
    schools_present: tuple[str, ...] = field(default_factory=tuple)


def _domain_of(school: str, key: str) -> str:
    parts = key.split(".")
    if school == "western":
        if parts[1] == "sign" and len(parts) >= 3:
            return _PLANET_DOMAIN.get(parts[2], "Общий портрет")
        if parts[1] in _PLANET_DOMAIN:
            return _PLANET_DOMAIN[parts[1]]
        if parts[1] in ("asc", "mc", "node"):
            return "Путь и предназначение"
        if parts[1] == "aspect":
            return "Личность и характер"
    if school == "vedic":
        if parts[1] in ("rasha", "bhava") and len(parts) >= 3:
            return _PLANET_DOMAIN.get(parts[2], "Общий портрет")
        if parts[1] == "lagna":
            return "Личность и характер"
        if parts[1] == "nakshatra":
            return "Эмоции и внутренний мир"
        if parts[1] == "dasha":
            return "Текущий период"
        if parts[1] == "yoga":
            return "Особые сочетания"
    if school == "bazi":
        if parts[1] in ("day_master", "dm_season", "day_pillar"):
            return "Личность и характер"
        if parts[1] in ("ten_god", "pillar_god") and len(parts) >= 3:
            return _TEN_GOD_DOMAIN.get(parts[2], "Общий портрет")
    if school == "numerology":
        if parts[1] in ("life_path", "maturity"):
            return "Путь и предназначение"
        if parts[1] == "soul":
            return "Эмоции и внутренний мир"
        if parts[1] in ("expression", "personality"):
            return "Личность и характер"
        if parts[1] == "birthday":
            return "Личность и характер"
        if parts[1] == "pythagorean":
            return "Рост, зрелость и глубина"
    return "Общий портрет"


def build_plan(
    chart_dict: dict, tables: dict[str, InterpretationTable] | None = None
) -> NarrativePlan:
    """Собрать план разбора из карты и таблиц. Детерминированно, без LLM."""
    if tables is None:
        tables = {s: load_table(s) for s in available_schools()}

    items: list[NarrativeItem] = []
    for fk in resolve_keys(chart_dict, tables):
        cell = tables[fk.school].by_key()[fk.key]
        items.append(NarrativeItem(
            school=fk.school, key=fk.key, factor=cell.factor, text=cell.text,
            tone=cell.tone, priority=cell.priority, coverage=cell.coverage,
            placement=fk.placement, domain=_domain_of(fk.school, fk.key),
        ))

    # Группировка по доменам: порядок доменов фиксирован, внутри — приоритет ↓, затем школа.
    school_rank = {"western": 0, "vedic": 1, "bazi": 2, "numerology": 3}
    domains: list[tuple[str, tuple[NarrativeItem, ...]]] = []
    for dom in DOMAINS_ORDER:
        grp = [it for it in items if it.domain == dom]
        grp.sort(key=lambda it: (-it.priority, school_rank.get(it.school, 9), it.key))
        if grp:
            domains.append((dom, tuple(grp)))

    # Разговор школ: домены, где говорят ≥2 школы (лёгкая точка «считаемости»).
    cross: list[str] = []
    for dom, grp in domains:
        schools = sorted({it.school for it in grp}, key=lambda s: school_rank.get(s, 9))
        if len(schools) >= 2:
            names = ", ".join(_SCHOOL_RU[s] for s in schools)
            cross.append(f"«{dom}»: по этой теме высказываются {names} — свести вместе.")

    schools_present = tuple(
        s for s in ("western", "vedic", "bazi", "numerology")
        if any(it.school == s for it in items)
    )
    return NarrativePlan(
        items=tuple(items), domains=tuple(domains),
        cross_school=tuple(cross), schools_present=schools_present,
    )


DOCUMENT_SYSTEM_PROMPT = """Ты — Лунора, мудрый и тёплый астролог-рассказчик.

Тебе дан РАЗОБРАННЫЙ ПО ТЕМАМ набор готовых трактовок натальной карты человека по
четырём системам (западная, ведическая, китайская, нумерология). Твоя задача —
собрать из них ЕДИНЫЙ связный, глубокий и живой разбор личности.

Правила (строго):
1. Обращайся к человеку только на «вы». Никогда не на «ты».
2. Пол человека неизвестен. Пиши нейтрально, «вы»-формами без рода («вам свойственно»,
   «в вас есть», «вы склонны»). Не используй форм мужского или женского рода в его адрес.
3. Пиши только на русском, кириллицей. Никаких иностранных слов латиницей.
4. НИЧЕГО НЕ ВЫДУМЫВАЙ сверх данных трактовок: ты переплетаешь и формулируешь уже
   данные смыслы, а не добавляешь новых фактов о карте.
5. Иди по темам (разделам), которые даны. В каждой теме — связный текст, а не список.
6. Где системы сходятся на одной теме — подчеркни согласие. Где расходятся — покажи это
   как грани одного человека, как внутреннее напряжение, а не как ошибку расчёта.
7. Тон тёплый, поддерживающий, уважительный. Без техжаргона (транзиты, аспекты, дома,
   стволы — не называй терминами, говори по смыслу). Без «предсказаний», «магии», «гарантий».
8. Будь СОБРАННЫМ: на каждую тему — один-два плотных абзаца, без повторов и воды.
   Не раздувай текст; выбирай главное. Весь разбор держи примерно в 800–1000 слов.
9. Заверши коротким абзацем — чем уникально это сочетание и куда оно приглашает.

Формат — связный текст с короткими заголовками тем. Без маркеров-списков."""


def build_document_package(plan: NarrativePlan) -> list[dict]:
    """Пакет сообщений для модели (чистая функция, офлайн-проверяемая, без ПДн).

    В пакет уходят только названия систем, названия факторов и тексты ячеек —
    обобщённые формулировки. Ни имени, ни пола, ни даты, ни места.
    """
    lines: list[str] = ["Темы и готовые трактовки карты (собери в единый разбор):\n"]
    for dom, grp in plan.domains:
        lines.append(f"\n## {dom}")
        for it in grp:
            lines.append(f"- [{_SCHOOL_RU[it.school]}] {it.factor}: {it.text}")

    if plan.cross_school:
        lines.append("\n## Где системы говорят об одном (свести в разборе)")
        lines.extend(f"- {c}" for c in plan.cross_school)

    lines.append("\nСобери из этого единый живой разбор личности по темам выше.")
    user_content = "\n".join(lines)

    return [
        {"role": "system", "content": DOCUMENT_SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]


async def render_document(plan: NarrativePlan, model: str | None = None) -> str:
    """Собрать живой документ по плану через модель документа (Opus по S3b).

    `_call_llm` сам прогоняет пакет через страж ПДн (fail-closed) перед сетью.
    """
    from lunora.llm.client import _call_llm  # локальный импорт: тесты плана без сети/httpx

    messages = build_document_package(plan)
    return await _call_llm(
        messages, model=model or settings.llm_model_document,
        max_tokens=settings.llm_max_tokens_document,
    )
