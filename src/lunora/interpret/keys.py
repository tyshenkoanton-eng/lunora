"""S4-4a: резолвер факторов карты → ключи таблиц интерпретаций.

Из продуктовой карты (`chart_to_dict(FullChart)`, ключи `western`/`vedic`/`chinese`/
`numerology`) детерминированно выводит множество ключей ячеек `data/interpretations/*.json`,
которые применимы к ЭТОЙ карте. Это шаг цепочки Signal → Claim: «что рассчитано» →
«какие готовые смыслы к этому относятся».

Жёсткое правило (канон «не выдумываем что не можем посчитать»):
- ключ выводится, только если соответствующая ячейка ЕСТЬ в таблице; иначе — пропуск;
- никаких ПДн: работаем с обобщёнными факторами (знак, дом, число, стихия), а не с
  именем/полом/датой/местом;
- мосты имён (кириллица движка ↔ слаги таблиц) берём из констант движков, чтобы не
  разъезжаться с расчётным ядром.

Границы v1 (документировано, не выдумано — добираем позже):
  запад — без `ruler.*`; веда — без `lord.*`; Ба-Цзы — без `element_balance.*`,
  `growth_phase.*`, `combination.*`; нумерология — без `personal_year`/`sphere`/`karma`/
  `pinnacle`/`challenge` (требуют производных расчётов или порогов, не хранятся в карте).
"""

from __future__ import annotations

from dataclasses import dataclass

from lunora.engines import bazi as _bazi
from lunora.engines import vedic as _vedic
from lunora.engines import western as _west
from lunora.interpret.tables import InterpretationTable, available_schools, load_table

# ── Мосты имён (кириллица движка ↔ слаги таблиц) ──────────────────────────────

# Личные + высшие планеты запада → английский слаг ключа.
_WEST_PLANET_EN: dict[str, str] = {
    "Солнце": "sun", "Луна": "moon", "Меркурий": "mercury", "Венера": "venus",
    "Марс": "mars", "Юпитер": "jupiter", "Сатурн": "saturn", "Уран": "uranus",
    "Нептун": "neptune", "Плутон": "pluto",
}

# Ведические грахи (кириллица движка) → слаг. Классические — из констант движка;
# Раху/Кету добавлены явно (знаками не управляют, но в раши/бхаве присутствуют).
_VED_GRAHA_EN: dict[str, str] = {ru: en for en, ru in _vedic._GRAHA_NAMES}
_VED_GRAHA_EN.update({"Раху": "rahu", "Кету": "ketu"})

# Десять богов Ба-Цзы: иероглиф → слаг ключа.
_TEN_GOD_EN: dict[str, str] = {
    "比肩": "friend", "劫财": "rob_wealth", "食神": "eating_god", "伤官": "hurting_officer",
    "正财": "direct_wealth", "偏财": "indirect_wealth", "正官": "direct_officer",
    "七杀": "seven_killings", "正印": "direct_resource", "偏印": "indirect_resource",
}

# Небесные стволы → пиньинь-слаг (порядок строго как `engines.bazi.STEMS`).
_STEM_PINYIN: tuple[str, ...] = (
    "jia", "yi", "bing", "ding", "wu", "ji", "geng", "xin", "ren", "gui",
)

# Йоги: каноническое имя движка → слаг таблицы (best-effort; неизвестное пропускаем).
_YOGA_SLUG: dict[str, str] = {
    "gajakesari": "gajakesari", "kemadruma": "kemadruma", "sunapha": "sunapha",
    "anapha": "anapha", "pancha_mahapurusha": "pancha_mahapurusha",
    "budhaditya": "budhaditya", "shakata": "shakata", "dhana": "dhana",
    "chandra_mangala": "chandra_mangala", "raja": "raja", "shoola": "shoola",
}

# Типы аспектов (кириллица/латиница движка) → слаг таблицы.
_ASPECT_EN: dict[str, str] = {
    "conjunction": "conjunction", "opposition": "opposition", "square": "square",
    "trine": "trine", "sextile": "sextile",
    "Соединение": "conjunction", "Оппозиция": "opposition", "Квадрат": "square",
    "Тригон": "trine", "Секстиль": "sextile",
}

# Управитель знака (традиционный, чтобы всегда разрешался в присутствующую планету).
_WEST_SIGN_RULER: dict[str, str] = {
    "Овен": "Марс", "Телец": "Венера", "Близнецы": "Меркурий", "Рак": "Луна",
    "Лев": "Солнце", "Дева": "Меркурий", "Весы": "Венера", "Скорпион": "Марс",
    "Стрелец": "Юпитер", "Козерог": "Сатурн", "Водолей": "Сатурн", "Рыбы": "Юпитер",
}

# Слаг типа аспекта → русская подпись (для описания факта без латиницы).
_ASPECT_RU: dict[str, str] = {
    "conjunction": "соединение", "opposition": "оппозиция", "square": "квадрат",
    "trine": "тригон", "sextile": "секстиль",
}

# Порядок планет для канонического a.b в ключе аспекта.
_WEST_ASPECT_ORDER: dict[str, int] = {
    "sun": 0, "moon": 1, "mercury": 2, "venus": 3, "mars": 4, "jupiter": 5,
    "saturn": 6, "uranus": 7, "neptune": 8, "pluto": 9,
}

_MAX_ASPECTS = 8  # топ-N по орбу (как в format_chart_data, но шире для документа)


@dataclass(frozen=True, slots=True)
class FactorKey:
    """Применимый к карте ключ ячейки + обобщённое описание факта (без ПДн)."""

    school: str
    key: str
    placement: str  # человекочитаемое описание факта карты (знак/дом/число), без ПДн


def _sign_idx(sign: str) -> int | None:
    return _west.SIGNS.index(sign) + 1 if sign in _west.SIGNS else None


def _rashi_idx(sign: str) -> int | None:
    return _vedic.RASHIS.index(sign) + 1 if sign in _vedic.RASHIS else None


def _nak_idx(name: str) -> int | None:
    return _vedic.NAKSHATRAS.index(name) + 1 if name in _vedic.NAKSHATRAS else None


def _jiazi_index(stem_char: str, branch_char: str) -> int | None:
    """Номер столпа в шестидесятеричном цикле (1..60) по стволу и ветви."""
    if stem_char not in _bazi.STEMS or branch_char not in _bazi.BRANCHES:
        return None
    s, b = _bazi.STEMS.index(stem_char), _bazi.BRANCHES.index(branch_char)
    for i in range(60):
        if i % 10 == s and i % 12 == b:
            return i + 1
    return None


# Ветвь месяца → сезон господина дня (寅卯辰 весна, 巳午未 лето, 申酉戌 осень, 亥子丑 зима).
_BRANCH_SEASON: dict[str, str] = {
    "寅": "spring", "卯": "spring", "辰": "spring",
    "巳": "summer", "午": "summer", "未": "summer",
    "申": "autumn", "酉": "autumn", "戌": "autumn",
    "亥": "winter", "子": "winter", "丑": "winter",
}

_PILLAR_RU: dict[str, str] = {"year": "года", "month": "месяца", "day": "дня", "hour": "часа"}
_SEASON_RU: dict[str, str] = {"spring": "весны", "summer": "лета", "autumn": "осени",
                              "winter": "зимы"}


def _west_keys(w: dict) -> list[FactorKey]:
    out: list[FactorKey] = []
    planets = w.get("planets") or []
    by_name = {p.get("name"): p for p in planets if p.get("name")}

    # Планеты в знаках и домах.
    for ru, en in _WEST_PLANET_EN.items():
        p = by_name.get(ru)
        if not p:
            continue
        si = _sign_idx(p.get("sign", ""))
        if si is not None:
            out.append(FactorKey("western", f"western.sign.{en}.{si}",
                                 f"{ru} в знаке {p['sign']}"))
        house = p.get("house_whole") or p.get("house")
        if house:
            out.append(FactorKey("western", f"western.{en}.{house}", f"{ru} в {house} доме"))

    # Углы: ASC/MC в знаке.
    for angle_key, label in (("asc", "Асцендент"), ("mc", "Середина неба")):
        a = w.get(angle_key)
        if a and (si := _sign_idx(a.get("sign", ""))) is not None:
            out.append(FactorKey("western", f"western.{angle_key}.{si}",
                                 f"{label} в знаке {a['sign']}"))

    # Северный узел (Раху) в знаке и доме.
    node = by_name.get("Раху")
    if node:
        if (si := _sign_idx(node.get("sign", ""))) is not None:
            out.append(FactorKey("western", f"western.node.sign.{si}",
                                 f"Северный узел в знаке {node['sign']}"))
        nh = node.get("house_whole") or node.get("house")
        if nh:
            out.append(FactorKey("western", f"western.node.house.{nh}",
                                 f"Северный узел в {nh} доме"))

    # Аспекты: топ-N по орбу, канонический порядок a.b.
    aspects = sorted((w.get("aspects") or []), key=lambda a: a.get("orb", 999))[:_MAX_ASPECTS]
    for a in aspects:
        p1 = _WEST_PLANET_EN.get(a.get("planet1", ""))
        p2 = _WEST_PLANET_EN.get(a.get("planet2", ""))
        at = _ASPECT_EN.get(a.get("aspect_type", ""))
        if not (p1 and p2 and at):
            continue
        lo, hi = sorted((p1, p2), key=lambda x: _WEST_ASPECT_ORDER.get(x, 99))
        out.append(FactorKey("western", f"western.aspect.{lo}.{hi}.{at}",
                             f"{a['planet1']}–{a['planet2']}: {_ASPECT_RU.get(at, at)}"))

    # Управители домов: управитель знака на куспиде дома N → дом M, где стоит эта планета.
    ru_house = {ru: (p.get("house_whole") or p.get("house")) for ru, p in by_name.items()}
    for h in w.get("houses") or []:
        n = h.get("number")
        ruler_ru = _WEST_SIGN_RULER.get(h.get("sign", ""))
        if not n or not ruler_ru:
            continue
        m = ru_house.get(ruler_ru)
        if m:
            out.append(FactorKey("western", f"western.ruler.{n}.{m}",
                                 f"управитель {n}-го дома ({ruler_ru}) в {m}-м доме"))
    return out


def _vedic_keys(v: dict) -> list[FactorKey]:
    out: list[FactorKey] = []
    for p in v.get("planets") or []:
        en = _VED_GRAHA_EN.get(p.get("name", ""))
        if not en:
            continue
        ri = _rashi_idx(p.get("sign", ""))
        if ri is not None:
            out.append(FactorKey("vedic", f"vedic.rasha.{en}.{ri}",
                                 f"{p['name']} в раши {p['sign']}"))
        house = p.get("house_whole") or p.get("house")
        if house:
            out.append(FactorKey("vedic", f"vedic.bhava.{en}.{house}",
                                 f"{p['name']} в {house} бхаве"))

    if (lagna := v.get("lagna_sign")) and (ri := _rashi_idx(lagna)) is not None:
        out.append(FactorKey("vedic", f"vedic.lagna.{ri}", f"Лагна в раши {lagna}"))

    nak = v.get("moon_nakshatra")
    if nak and (ni := _nak_idx(nak.get("name", ""))) is not None:
        out.append(FactorKey("vedic", f"vedic.nakshatra.moon.{ni}",
                             f"Луна в накшатре {nak['name']}"))

    if (maha := v.get("active_maha")) and (en := _VED_GRAHA_EN.get(maha)):
        out.append(FactorKey("vedic", f"vedic.dasha.{en}", f"Активная махадаша: {maha}"))

    for y in v.get("yogas") or []:
        slug = _YOGA_SLUG.get(y.get("name", "")) or _YOGA_SLUG.get(y.get("family", ""))
        if slug:
            out.append(FactorKey("vedic", f"vedic.yoga.{slug}", f"Йога: {y.get('name') or slug}"))

    # Управители бхав: лагна (цельные знаки) → знак бхавы N → его управитель → бхава M.
    lagna = v.get("lagna_sign")
    if lagna in _vedic.RASHIS:
        lagna_i = _vedic.RASHIS.index(lagna)
        graha_bhava = {
            p.get("name"): (p.get("house_whole") or p.get("house"))
            for p in v.get("planets") or []
        }
        for n in range(1, 13):
            sign_i = (lagna_i + n - 1) % 12
            lord_ru = _vedic.RASHI_LORDS[sign_i]
            m = graha_bhava.get(lord_ru)
            if m:
                out.append(FactorKey("vedic", f"vedic.lord.{n}.{m}",
                                     f"управитель {n}-й бхавы ({lord_ru}) в {m}-й бхаве"))
    return out


def _bazi_keys(c: dict) -> list[FactorKey]:
    out: list[FactorKey] = []
    dm_char = c.get("day_master", "")
    dm_en = _STEM_PINYIN[_bazi.STEMS.index(dm_char)] if dm_char in _bazi.STEMS else None
    if dm_en:
        out.append(FactorKey("bazi", f"bazi.day_master.{dm_en}",
                             f"Господин дня: {dm_char} ({c.get('day_master_element', '')})"))

    # Десять богов проявленных стволов: уникальные боги + пер-столповые.
    seen_god: set[str] = set()
    for tg in c.get("ten_gods") or []:
        if tg.get("source") != "manifest":
            continue
        slug = _TEN_GOD_EN.get(tg.get("god", ""))
        if not slug:
            continue
        if slug not in seen_god:
            out.append(FactorKey("bazi", f"bazi.ten_god.{slug}", f"Десятый бог: {tg['god']}"))
            seen_god.add(slug)
        pos = tg.get("position", "")  # year.stem | month.stem | hour.stem | day.stem
        pillar = pos.split(".")[0] if pos else ""
        if pillar in ("year", "month", "day", "hour"):
            out.append(FactorKey("bazi", f"bazi.pillar_god.{slug}.{pillar}",
                                 f"{tg['god']} в столпе {_PILLAR_RU[pillar]}"))

    # Сезон господина дня (по ветви месяца).
    month = c.get("month_pillar") or {}
    season = _BRANCH_SEASON.get(month.get("branch", ""))
    if dm_en and season:
        out.append(FactorKey("bazi", f"bazi.dm_season.{dm_en}.{season}",
                             f"Господин дня {dm_char} в сезоне {_SEASON_RU[season]}"))

    # Столп дня (шестидесятеричный).
    day = c.get("day_pillar") or {}
    jz = _jiazi_index(day.get("stem", ""), day.get("branch", ""))
    if jz:
        out.append(FactorKey("bazi", f"bazi.day_pillar.{jz}",
                             f"Столп дня: {day.get('stem', '')}{day.get('branch', '')}"))
    return out


def _num_keys(n: dict) -> list[FactorKey]:
    out: list[FactorKey] = []
    if lp := n.get("life_path"):
        out.append(FactorKey("numerology", f"numerology.life_path.{lp}",
                             f"Число жизненного пути: {lp}"))
    if bd := n.get("birthday_number"):
        out.append(FactorKey("numerology", f"numerology.birthday.{bd}",
                             f"Число дня рождения: {bd}"))

    # Контур имени (F04): Выражение/Душа/Личность/Зрелость.
    name_slug = {"expression": "expression", "heart": "soul", "persona": "personality",
                 "maturity": "maturity"}
    labels = {"expression": "Выражение", "heart": "Душа", "persona": "Личность",
              "maturity": "Зрелость"}
    for engine_key, slug in name_slug.items():
        nn = (n.get("name_numbers") or {}).get(engine_key) or {}
        val = nn.get("value")
        if val:
            out.append(FactorKey("numerology", f"numerology.{slug}.{val}",
                                 f"Число «{labels[engine_key]}»: {val}"))

    # Психоматрица: присутствие цифр в квадрате.
    pyth = n.get("pythagoras") or {}
    for digit, count in sorted((pyth.get("cells") or {}).items()):
        if int(count) > 0:
            out.append(FactorKey("numerology",
                                 f"numerology.pythagorean.quantity.{digit}",
                                 f"В квадрате есть цифра {digit} (×{count})"))
    return out


def resolve_keys(
    chart_dict: dict, tables: dict[str, InterpretationTable] | None = None
) -> list[FactorKey]:
    """Применимые ключи ячеек для карты. Возвращаются ТОЛЬКО ключи, для которых есть
    ячейка в таблице школы (нет ячейки → нет смысла → пропуск, не выдумываем).

    Порядок детерминирован: запад → веда → Ба-Цзы → нумерология, внутри — порядок вывода
    планет/факторов движка.
    """
    if tables is None:
        tables = {s: load_table(s) for s in available_schools()}

    raw: list[FactorKey] = []
    raw += _west_keys(chart_dict.get("western") or {})
    raw += _vedic_keys(chart_dict.get("vedic") or {})
    raw += _bazi_keys(chart_dict.get("chinese") or {})
    raw += _num_keys(chart_dict.get("numerology") or {})

    out: list[FactorKey] = []
    seen: set[tuple[str, str]] = set()
    for fk in raw:
        table = tables.get(fk.school)
        if table is None:
            continue
        if fk.key not in table.by_key():
            continue  # нет ячейки — пропуск
        ident = (fk.school, fk.key)
        if ident in seen:
            continue
        seen.add(ident)
        out.append(fk)
    return out
