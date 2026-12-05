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
    "bazi": "Ба-Цзы",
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

# Заголовок первой подсекции «Трактовки Луноры» для каждой темы (прототип
# 02-report.html, TH1; вторая подсекция всегда «Что мешает»). По теме «Мышление»
# у прототипа ключа нет — берём осмысленный заголовок вместо дефолта.
_TH1: dict[str, str] = {
    "Характер и внутренний мир": "Как вы устроены",
    "Мышление и решения": "Как вы думаете",
    "Отношения и любовь": "Как вы сближаетесь",
    "Работа и карьера": "Как вы работаете",
    "Таланты и способности": "Как вы учитесь",
    "Деньги и достаток": "Как деньги приходят",
    "Энергия и здоровье": "Откуда берутся силы",
    "Семья и род": "Что идёт из рода",
    "Путь и предназначение": "Куда всё ведёт",
    "Периоды жизни": "Что за этап сейчас",
    "Кризисы и переломы": "Как вы проходите трудное",
}

# Точная формулировка молчащей школы из прототипа (schSilentNote / silent-блок).
SILENT_NOTE = "В этой системе нет инструмента для расчёта такой темы."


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
    th1: str  # заголовок первой подсекции «Трактовки Луноры» (прототип TH1)
    by_school: tuple[tuple[str, tuple[NarrativeItem, ...]], ...]  # школа → её ячейки
    silent: tuple[str, ...]  # школы, молчащие по теме (имена школ)
    speaking_families: tuple[str, ...]  # семейства, у которых есть голос
    agreement_label: str  # сводка по семействам (agreement-rules §3)


@dataclass(frozen=True, slots=True)
class NarrativePlan:
    items: tuple[NarrativeItem, ...]
    themes: tuple[ThemeBlock, ...]
    schools_present: tuple[str, ...]
    # Артефакты школ (чертежи) для технического раздела «Как это посчитано».
    # Школа → строки артефакта (чистый русский, без ПДн): напр. положения планет,
    # четыре столпа, квадрат Пифагора, раши-карта.
    artifacts: tuple[tuple[str, tuple[str, ...]], ...] = ()


def _west_artifact(w: dict) -> tuple[str, ...]:
    """Натальная карта: планеты по знакам/домам, асцендент, середина неба."""
    lines: list[str] = []
    asc = w.get("asc") or {}
    mc = w.get("mc") or {}
    if asc.get("sign"):
        lines.append(f"Асцендент (восходящий знак): {asc['sign']}")
    if mc.get("sign"):
        lines.append(f"Середина неба (вершина карьеры): {mc['sign']}")
    for pl in w.get("planets", []):
        house = pl.get("house")
        retro = " ℞" if pl.get("retrograde") else ""
        where = f", {house}-й дом" if house else ""
        lines.append(f"{pl['name']} — {pl['sign']}{where}{retro}")
    return tuple(lines)


def _vedic_artifact(v: dict) -> tuple[str, ...]:
    """Раши-карта (D1): лагна, грахи по раши/бхавам, накшатра Луны, активная даша."""
    lines: list[str] = []
    if v.get("lagna_sign"):
        lines.append(f"Лагна (восходящий раши): {v['lagna_sign']}")
    nak = v.get("moon_nakshatra") or {}
    if nak.get("name"):
        pada = f", пада {nak['pada']}" if nak.get("pada") else ""
        lines.append(f"Накшатра Луны: {nak['name']}{pada}")
    for pl in v.get("planets", []):
        house = pl.get("house")
        where = f", {house}-я бхава" if house else ""
        lines.append(f"{pl['name']} — {pl['sign']}{where}")
    if v.get("active_maha"):
        antara = v.get("active_antara")
        tail = f" (под-период: {antara})" if antara else ""
        lines.append(f"Текущая махадаша: {v['active_maha']}{tail}")
    return tuple(lines)


def _bazi_artifact(c: dict) -> tuple[str, ...]:
    """Четыре столпа судьбы: год/месяц/день/час (стихия · инь/ян · животное)."""
    lines: list[str] = []
    dm_el = c.get("day_master_element")
    dm_yy = (c.get("day_pillar") or {}).get("yin_yang")
    if dm_el:
        yy = f"{dm_yy}-" if dm_yy else ""
        lines.append(f"Мастер дня (стержень личности): {yy}{dm_el}")
    labels = [
        ("year_pillar", "Столп года (род, детство)"),
        ("month_pillar", "Столп месяца (зрелость, дело)"),
        ("day_pillar", "Столп дня (вы и партнёрство)"),
        ("hour_pillar", "Столп часа (дети, итог)"),
    ]
    for key, label in labels:
        p = c.get(key) or {}
        if p.get("element"):
            yy = f"{p.get('yin_yang')}-" if p.get("yin_yang") else ""
            animal = f" · {p['animal']}" if p.get("animal") else ""
            lines.append(f"{label}: {yy}{p['element']}{animal}")
    return tuple(lines)


_SQUARE_ROWS: tuple[tuple[str, str, str], ...] = (
    ("1", "4", "7"), ("2", "5", "8"), ("3", "6", "9"),
)
_CELL_MEANING: dict[str, str] = {
    "1": "характер, воля", "2": "энергия", "3": "интерес к знанию",
    "4": "здоровье", "5": "логика, интуиция", "6": "труд, руки",
    "7": "удача, талант", "8": "долг, забота", "9": "память, ум",
}


def _numerology_artifact(n: dict) -> tuple[str, ...]:
    """Квадрат Пифагора (психоматрица) + жизненный путь и число рождения."""
    lines: list[str] = []
    sq = n.get("pythagoras") or {}
    cells = sq.get("cells") or {}
    if cells:
        lines.append("Квадрат Пифагора (сколько раз цифра встречается в дате):")
        for row in _SQUARE_ROWS:
            parts = []
            for d in row:
                cnt = int(cells.get(d, cells.get(int(d), 0)) or 0)
                filled = (d * cnt) if cnt else "—"
                parts.append(f"{d}: {filled} ({_CELL_MEANING[d]})")
            lines.append("  " + " | ".join(parts))
    if n.get("life_path") is not None:
        lines.append(f"Число жизненного пути: {n['life_path']}")
    if n.get("birthday_number") is not None:
        lines.append(f"Число дня рождения: {n['birthday_number']}")
    return tuple(lines)


def build_artifacts(chart_dict: dict) -> tuple[tuple[str, tuple[str, ...]], ...]:
    """Чертежи всех школ для раздела «Как это посчитано» (чистый русский, без ПДн)."""
    builders = [
        ("western", _west_artifact, chart_dict.get("western", {})),
        ("vedic", _vedic_artifact, chart_dict.get("vedic", {})),
        ("bazi", _bazi_artifact, chart_dict.get("chinese", {})),
        ("numerology", _numerology_artifact, chart_dict.get("numerology", {})),
    ]
    out: list[tuple[str, tuple[str, ...]]] = []
    for school, fn, src in builders:
        lines = fn(src)
        if lines:
            out.append((school, lines))
    return tuple(out)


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
            title=title, subtitle=subtitle, th1=_TH1.get(title, "Как это устроено"),
            by_school=tuple(by_school),
            silent=silent, speaking_families=fams,
            agreement_label=_agreement_label(len(fams)),
        ))

    schools_present = tuple(s for s in _SCHOOL_ORDER if any(it.school == s for it in items))
    return NarrativePlan(
        items=tuple(items), themes=tuple(themes), schools_present=schools_present,
        artifacts=build_artifacts(chart_dict),
    )


# Слаг темы на фронте (TORDER прототипа) → канонический русский заголовок.
THEME_SLUGS: tuple[tuple[str, str], ...] = (
    ("tCharacter", "Характер и внутренний мир"),
    ("tMind", "Мышление и решения"),
    ("tLove", "Отношения и любовь"),
    ("tWork", "Работа и карьера"),
    ("tTalent", "Таланты и способности"),
    ("tMoney", "Деньги и достаток"),
    ("tEnergy", "Энергия и здоровье"),
    ("tFamily", "Семья и род"),
    ("tPurpose", "Путь и предназначение"),
    ("tPeriod", "Периоды жизни"),
    ("tCrisis", "Кризисы и переломы"),
)
_SLUG_TO_TITLE: dict[str, str] = dict(THEME_SLUGS)
_TITLE_TO_SLUG: dict[str, str] = {t: s for s, t in THEME_SLUGS}
# Тема с медицинским дисклеймером (прототип d.med).
_MEDICAL_THEME = "Энергия и здоровье"


def title_for_slug(slug: str) -> str | None:
    return _SLUG_TO_TITLE.get(slug)


def slug_for_title(title: str) -> str | None:
    return _TITLE_TO_SLUG.get(title)


def find_theme(plan: NarrativePlan, title: str) -> ThemeBlock | None:
    for tb in plan.themes:
        if tb.title == title:
            return tb
    return None


def is_medical_theme(title: str) -> bool:
    return title == _MEDICAL_THEME


def theme_digest(items: tuple[NarrativeItem, ...], limit: int = 300) -> str:
    """Выжимка голоса школы по теме: текст ведущей ячейки, по целым предложениям.

    Копию текста не плодим (как и чертежи школ — из самой ячейки): берём ячейку
    наибольшего приоритета и обрезаем по границе предложения, не на полуслове.
    """
    if not items:
        return ""
    text = " ".join(items[0].text.split())
    if len(text) <= limit:
        return text
    out = ""
    buf = ""
    for ch in text:
        buf += ch
        if ch in ".!?":
            if out and len(out) + len(buf) > limit:
                break
            out += buf
            buf = ""
    return (out or text[:limit]).strip()


THEME_SYSTEM_PROMPT = """Ты — Лунора, мудрый и тёплый астролог-рассказчик.

Тебе дан материал по ОДНОЙ теме разбора: готовые трактовки от систем, которые
имеют инструмент её считать. Собери «Трактовку Луноры» по этой теме.

Верни СТРОГО JSON без обрамления, с ключами:
{
  "lead": "одно сильное предметное предложение о сути темы у человека",
  "how": "абзац: как это устроено в человеке, конкретно (черты, выборы, ситуации)",
  "hinders": "абзац: где тень, риск, что сбивает",
  "diverge": "если системы расходятся — абзац про расхождение, иначе пустая строка",
  "todo": ["2–3 бережных конкретных шага"]
}

Правила голоса (строго):
- Только на «вы», никогда на «ты». Пол неизвестен — нейтральные формы без рода.
- Только русский, кириллицей. Без латиницы.
- Ничего не выдумывай сверх данных трактовок. Без «предсказаний», «магии», «гарантий».
- Никаких положений, домов, градусов, столпов, чисел — только смысл.
- Сводного балла/процента не давай."""


def _theme_package_text(tb: ThemeBlock) -> str:
    lines = [
        f"ТЕМА: {tb.title} — {tb.subtitle}",
        f"(согласие школ: {tb.agreement_label}; "
        f"заголовок подсекции «как устроено»: «{tb.th1}»)\n",
        "Материал по говорящим системам:",
    ]
    for school, s_items in tb.by_school:
        lines.append(f"\n[{_SCHOOL_RU[school]}]:")
        for it in s_items:
            lines.append(f"  - {it.text}")
    if tb.silent:
        lines.append("\nМолчат (инструмента по теме нет): " + ", ".join(tb.silent))
    lines.append("\nСобери JSON «Трактовки Луноры» строго по формату выше.")
    return "\n".join(lines)


def build_theme_package(tb: ThemeBlock) -> list[dict]:
    return [
        {"role": "system", "content": THEME_SYSTEM_PROMPT},
        {"role": "user", "content": _theme_package_text(tb)},
    ]


def parse_theme_response(raw: str) -> dict:
    """Разобрать JSON ответа модели fail-closed: мусор → woven=False, пустой свод."""
    import json

    empty = {"lead": "", "how": "", "hinders": "", "diverge": "", "todo": [],
             "woven": False}
    if not raw or not raw.strip():
        return empty
    s = raw.strip()
    if s.startswith("```"):
        s = s.split("\n", 1)[-1] if "\n" in s else s
        if s.endswith("```"):
            s = s[: -3]
        s = s.strip()
        if s.lower().startswith("json"):
            s = s[4:].strip()
    try:
        data = json.loads(s)
    except (ValueError, TypeError):
        return empty
    if not isinstance(data, dict):
        return empty
    lead = str(data.get("lead", "")).strip()
    how = str(data.get("how", "")).strip()
    hinders = str(data.get("hinders", "")).strip()
    diverge = str(data.get("diverge", "")).strip()
    todo_raw = data.get("todo", [])
    todo = [str(x).strip() for x in todo_raw if isinstance(x, str) and x.strip()] \
        if isinstance(todo_raw, list) else []
    if not (lead or how or hinders):
        return empty
    return {"lead": lead, "how": how, "hinders": hinders, "diverge": diverge,
            "todo": todo[:3], "woven": True}


async def render_theme(tb: ThemeBlock, model: str | None = None) -> dict:
    """«Трактовка Луноры» по одной теме через модель; при сбое — честный пустой свод.

    Голоса школ и молчащие — детерминированы (строятся отдельно из ячеек); здесь
    только свод. Если модель недоступна/вернула мусор — woven=False, свода нет,
    экран показывает голоса систем (fail-closed, всегда с содержанием).
    """
    from lunora.llm.client import _call_llm

    try:
        raw = await _call_llm(
            build_theme_package(tb), model=model or settings.llm_model_document,
            max_tokens=settings.llm_max_tokens_document,
        )
    except Exception:
        return parse_theme_response("")
    return parse_theme_response(raw)


DOCUMENT_SYSTEM_PROMPT = """Ты — Лунора, мудрый и тёплый астролог-рассказчик.

Тебе дан разбор карты человека, УЖЕ разложенный по темам и школам: по каждой теме —
готовые трактовки от тех систем, что имеют инструмент её считать, и отдельно —
технические данные (как это посчитано, чертежи школ). Собери из этого живой разбор.

КАНОН СТРУКТУРЫ (строго, не меняй порядок):

А. Сначала — все темы, тема за темой. Внутри каждой темы РОВНО такой порядок:
   1. Заголовок темы и короткая подпись.
   2. «Трактовка Луноры» — ведущий блок из трёх частей:
      • ведущая фраза — одно сильное предметное предложение о сути темы у человека;
      • подсекция с заголовком, который дан для темы (напр. «Как вы устроены»): как
        это устроено в человеке, конкретно;
      • подсекция «Что мешает»: где тень, риск, что сбивает.
      При расхождении школ — подсекция «Где школы расходятся» (расхождение — это
      содержание и ценность, а не ошибка). Пиши предметно: конкретные черты,
      ситуации, выборы; без общих слов вроде «гармония» и «потенциал» без расшифровки.
   3. Разделитель «Источники».
   4. Голоса школ по очереди, каждая своим подзаголовком, в порядке: Западная
      астрология, Ведическая астрология, Ба-Цзы, Нумерология. По каждой говорящей
      школе — короткая выжимка (2–4 предложения) того, ЧТО она говорит по теме,
      твоими словами. Только смысл; НИКАКИХ положений, домов, градусов, столпов,
      чисел — вся техника идёт в раздел Б.
   5. Молчащие школы — по каждой отдельная строка ровно так:
      «<Школа> — молчит. В этой системе нет инструмента для расчёта такой темы.»
   6. «Что с этим делать» — 2–3 бережных конкретных шага списком.

Б. В КОНЦЕ всего документа — раздел «Как это посчитано»: чертежи школ (натальная
   карта, раши-карта, четыре столпа, квадрат Пифагора). Справочный раздел — не
   растворяй его в темах и не тащи технику в блоки школ.

Правила голоса (строго):
- Только на «вы», никогда на «ты».
- Пол неизвестен: нейтральные «вы»-формы без рода. Никаких «вы родились/была/был».
- Только русский, кириллицей. Без латиницы.
- Ничего не выдумывай сверх данных трактовок и технических данных.
  Без «предсказаний», «магии», «гарантий».
- Сводного балла/процента по теме не давай: меры школ несопоставимы.

Пиши полно и тепло, не сокращай искусственно."""


def _package_text(plan: NarrativePlan) -> str:
    lines: list[str] = [
        f"Посчитано систем: {len(plan.schools_present)}. "
        f"Тем с материалом: {len(plan.themes)}.",
        "Часть А — темы (материал для «Трактовки Луноры» и выжимок школ). "
        "Часть Б — техника для раздела «Как это посчитано».\n",
        "=== ЧАСТЬ А. ТЕМЫ ===",
    ]
    for tb in plan.themes:
        lines.append(f"\n# ТЕМА: {tb.title} — {tb.subtitle}")
        lines.append(f"(согласие школ: {tb.agreement_label}; заголовок 1-й подсекции "
                     f"«Трактовки Луноры»: «{tb.th1}», затем подсекция «Что мешает»)")
        for school, s_items in tb.by_school:
            lines.append(f"\n[{_SCHOOL_RU[school]}] — материал для выжимки:")
            for it in s_items:
                lines.append(f"  - {it.text}")
        for name in tb.silent:
            lines.append(f"молчит: {name} — {SILENT_NOTE}")

    lines.append("\n\n=== ЧАСТЬ Б. КАК ЭТО ПОСЧИТАНО (чертежи школ, в конце) ===")
    for school, art in plan.artifacts:
        lines.append(f"\n[{_SCHOOL_RU[school]}] — чертёж:")
        for ln in art:
            lines.append(f"  {ln}")
    lines.append("\nСобери живой разбор строго в каноне структуры выше.")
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
