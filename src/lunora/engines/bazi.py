"""Движок Ба-Цзы (ENGINE-SPEC-РАСЧЕТ §5.1–5.5, §5.10; D-106, G17-S2b).

Сборка четырёх столпов поверх эфемеридного слоя (`_ephem`, доказан в S1):
- год и месяц — по абсолютному моменту относительно 12 цзе (§5.2/§5.3), «пять тигров» (五虎遁);
- день и час — по истинному солнечному времени места (§2.8), смена дня в 23:00 (§5.4),
  «пять крыс» (五鼠遁, §5.5);
- да-юнь — направление по секте и полу, Δ до/от цзе, возраст входа «три дня — год» (§5.10).

Scope S2b — столпы и да-юнь. S4-2b добавил скрытые стволы (§5.6, `bz.hidden_stems`) и баланс
стихий (§5.7: `bz.elements.count8`/`weighted`/`hidden_only`). S4-2d/2f добавили десять богов
(§5.8, `ten_god`) и силу господина дня (§5.11, `day_master_strength` — экспериментальная, голос
запрещён: в каноне порогов нет, правила авторские). Юншэнь (§5.12) — по-прежнему `known_gap`.
Движок НЕ импортирует оракулы (cnlunar, lunar-python) — ADR-001.
"""

from __future__ import annotations

import calendar
import math
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta

from lunora.calc import _ephem as eph
from lunora.engines.result import Result, Rule
from lunora.timeplace.resolve import ResolvedMoment

RULES_VERSION = "0.1.0"  # 0.x — до подписи практика (D-106)

# §5.1 кодировка
STEMS = ("甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸")
BRANCHES = ("子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥")
ELEMENTS = ("Дерево", "Огонь", "Земля", "Металл", "Вода")

LICHUN_LON = 315.0  # 立春 ли-чунь — долгота Солнца, начало солнечного года (месяц 寅)
# 12 цзе — долготы Солнца ≡ 15° (mod 30°): 315,345,15,…,285 (§5.3)
JIE_STEP = 30.0


# §5.6 — скрытые стволы (藏干): ветвь → стволы (本气 главный, 中气 средний, 余气 остаточный).
# Состав — Юань Хай Цзы Пин / Сань Мин Тун Хуэй. Индексы стволов по `STEMS`.
HIDDEN_STEMS: dict[int, tuple[int, ...]] = {
    0: (9,),         # 子 → 癸
    1: (5, 9, 7),    # 丑 → 己 癸 辛
    2: (0, 2, 4),    # 寅 → 甲 丙 戊
    3: (1,),         # 卯 → 乙
    4: (4, 1, 9),    # 辰 → 戊 乙 癸
    5: (2, 6, 4),    # 巳 → 丙 庚 戊
    6: (3, 5),       # 午 → 丁 己
    7: (5, 3, 1),    # 未 → 己 丁 乙
    8: (6, 8, 4),    # 申 → 庚 壬 戊
    9: (7,),         # 酉 → 辛
    10: (4, 7, 3),   # 戌 → 戊 辛 丁
    11: (8, 0),      # 亥 → 壬 甲
}
# §5.6 — веса по числу стволов в ветви (авторское правило Луноры; в каноне весов нет).
HIDDEN_WEIGHTS: dict[int, tuple[float, ...]] = {
    1: (1.0,),
    2: (0.7, 0.3),
    3: (0.6, 0.3, 0.1),
}


def _rule(name: str) -> Rule:
    return Rule(f"bz.{name}", RULES_VERSION)


def hidden_stems(branch: int) -> tuple[tuple[int, float], ...]:
    """§5.6: скрытые стволы ветви как пары (индекс ствола, вес). Главный ствол первый."""
    stems = HIDDEN_STEMS[branch % 12]
    return tuple(zip(stems, HIDDEN_WEIGHTS[len(stems)], strict=True))


# §5.8 — десять богов (十神) по (r, та же полярность с господином дня). Порядок ELEMENTS —
# цикл порождения (Дерево→Огонь→Земля→Металл→Вода), поэтому r = разница индексов стихий mod 5.
TEN_GODS: dict[tuple[int, bool], str] = {
    (0, True): "比肩", (0, False): "劫财",    # та же стихия
    (1, True): "食神", (1, False): "伤官",    # господин порождает (выход)
    (2, True): "偏财", (2, False): "正财",    # господин контролирует (богатство)
    (3, True): "七杀", (3, False): "正官",    # контролирует господина (власть)
    (4, True): "偏印", (4, False): "正印",    # порождает господина (ресурс)
}


def ten_god(stem: int, day_master: int) -> str:
    """§5.8: десять богов — отношение ствола к господину дня. r по стихии, p по полярности."""
    r = (stem // 2 - day_master // 2) % 5
    same_polarity = (stem % 2) == (day_master % 2)
    return TEN_GODS[(r, same_polarity)]


def stem_element(stem: int) -> str:
    return ELEMENTS[stem // 2]


def stem_is_yang(stem: int) -> bool:
    return stem % 2 == 0


def sexagenary_index(stem: int, branch: int) -> int:
    """Номер столпа 0…59 в 60-ричном цикле (0 = 甲子) по стволу и ветви (КТО)."""
    return (stem * 6 - branch * 5) % 60  # обращение (n%10, n%12) → n


def pillar_name(stem: int, branch: int) -> str:
    return STEMS[stem % 10] + BRANCHES[branch % 12]


def jdn(y: int, m: int, d: int) -> int:
    """Юлианский день григорианской даты (Флигель — Ван Фландерн, §5.4)."""
    a = (14 - m) // 12
    yy = y + 4800 - a
    mm = m + 12 * a - 3
    return d + (153 * mm + 2) // 5 + 365 * yy + yy // 4 - yy // 100 + yy // 400 - 32045


@dataclass(frozen=True, slots=True)
class Pillar:
    stem: int
    branch: int
    name: str
    element: str  # стихия ствола
    yang: bool


@dataclass(frozen=True, slots=True)
class DaYun:
    forward: bool  # прямое (順) / обратное (逆)
    delta_days: float  # Δ по TT: до следующего (прямое) или от предыдущего (обратное) цзе
    years: int
    months: int
    days: int
    entry_date: date
    decades: tuple[str, ...]  # столпы десятилетий 1…9


@dataclass(frozen=True)
class BaziChart:
    year: Pillar
    month: Pillar
    day: Pillar | None
    hour: Pillar | None
    dayun: DaYun | None
    sun_longitude: float
    tst: datetime | None  # истинное солнечное время места (без пояса)
    solar_year: int  # календарный год ли-чунь, предшествующего рождению
    month_index: int  # 0 = 寅 … 11 = 丑
    day_shifted: bool  # сработало правило 23:00 (столп дня = дата_TST + 1)
    has_time: bool
    dayun_not_computed: str | None  # no_sex / no_birth_time
    stability: str = "stable"


def _primary(moment: ResolvedMoment):
    hyp = next((h for h in moment.hypotheses if h.weight == "primary"), moment.hypotheses[0])
    return hyp.utc_start.astimezone(UTC)


def _month_index(sun_lon: float) -> int:
    return int(((sun_lon - LICHUN_LON) % 360.0) // 30.0)


def _solar_year(birth_utc: datetime) -> int:
    """§5.3: календарный год ли-чунь, предшествующего рождению (или совпадающего)."""
    near = eph.instant(datetime(birth_utc.year, 2, 4, tzinfo=UTC))
    lichun = eph.sun_longitude_instant(LICHUN_LON, near, window_days=5.0)
    if lichun.utc_datetime() > birth_utc:
        return birth_utc.year - 1
    return birth_utc.year


def _year_month_pillars(sun_lon: float, solar_year: int, m: int) -> tuple[Pillar, Pillar]:
    y_stem = (solar_year - 4) % 10
    y_branch = (solar_year - 4) % 12
    m_branch = (2 + m) % 12
    m_stem = (2 * y_stem + 2 + m) % 10  # 五虎遁
    return (
        Pillar(y_stem, y_branch, pillar_name(y_stem, y_branch), stem_element(y_stem),
               stem_is_yang(y_stem)),
        Pillar(m_stem, m_branch, pillar_name(m_stem, m_branch), stem_element(m_stem),
               stem_is_yang(m_stem)),
    )


def _day_hour_pillars(tst: datetime) -> tuple[Pillar, Pillar, bool]:
    day_date = tst.date()
    shifted = tst.time() >= time(23, 0, 0)
    if shifted:  # поздний час Крысы — следующему дню (§5.4, без деления 早/晚子时)
        day_date = day_date + timedelta(days=1)
    j = jdn(day_date.year, day_date.month, day_date.day)
    d_stem = (j + 9) % 10
    d_branch = (j + 1) % 12
    h_branch = ((tst.hour + 1) // 2) % 12  # 五鼠遁: 23–00:59 → 子
    h_stem = (2 * d_stem + h_branch) % 10
    return (
        Pillar(d_stem, d_branch, pillar_name(d_stem, d_branch), stem_element(d_stem),
               stem_is_yang(d_stem)),
        Pillar(h_stem, h_branch, pillar_name(h_stem, h_branch), stem_element(h_stem),
               stem_is_yang(h_stem)),
        shifted,
    )


def _jie_instant(birth, sun_lon: float, forward: bool):
    """Момент ближайшего цзе: следующего (прямое) или предыдущего (обратное)."""
    k = (sun_lon - 15.0) / JIE_STEP
    target = 15.0 + JIE_STEP * (math.floor(k) + 1) if forward else 15.0 + JIE_STEP * math.ceil(
        k) - JIE_STEP
    return eph.sun_longitude_instant(target % 360.0, birth, window_days=20.0)


def _dayun(birth, sun_lon: float, year_stem: int, month: Pillar,
           local_date: date, sex: str | None) -> DaYun | None:
    if sex not in ("m", "f"):
        return None
    yang = stem_is_yang(year_stem)
    forward = (yang and sex == "m") or (not yang and sex == "f")
    jie = _jie_instant(birth, sun_lon, forward)
    delta = abs(float(jie.tt) - float(birth.tt))  # сутки по TT
    years = int(delta // 3)
    r = delta - 3 * years
    months = int(4 * r)
    days = int((4 * r - months) * 30)
    y = local_date.year + years
    mo = local_date.month + months
    while mo > 12:
        mo -= 12
        y += 1
    day = min(local_date.day, calendar.monthrange(y, mo)[1])
    entry = date(y, mo, day) + timedelta(days=days)
    base = sexagenary_index(month.stem, month.branch)
    step = 1 if forward else -1
    decades = tuple(pillar_name((base + step * k) % 60, (base + step * k) % 60)
                    for k in range(1, 10))
    return DaYun(forward, round(delta, 3), years, months, days, entry, decades)


def chart(moment: ResolvedMoment, lat: float, lon: float, sex: str | None = None) -> BaziChart:
    """Карта Ба-Цзы на момент рождения; `lon` — геодезическая долгота (для TST, §2.8)."""
    birth_utc = _primary(moment)
    t = eph.instant(birth_utc)
    sun_lon = eph.body(t, "sun").lon
    m = _month_index(sun_lon)
    solar_year = _solar_year(birth_utc)
    year_p, month_p = _year_month_pillars(sun_lon, solar_year, m)

    has_time = moment.local_time is not None
    day_p = hour_p = None
    tst = None
    shifted = False
    dayun = None
    dayun_nc = None
    if has_time:
        tst = eph.true_solar_time(t, lon).tst
        day_p, hour_p, shifted = _day_hour_pillars(tst)
        dayun = _dayun(t, sun_lon, year_p.stem, month_p, moment.local_date, sex)
        if dayun is None:
            dayun_nc = "no_sex"
    else:
        dayun_nc = "no_birth_time"

    return BaziChart(
        year=year_p, month=month_p, day=day_p, hour=hour_p, dayun=dayun,
        sun_longitude=sun_lon, tst=tst, solar_year=solar_year, month_index=m,
        day_shifted=shifted, has_time=has_time, dayun_not_computed=dayun_nc,
    )


def snapshot(chart: BaziChart) -> dict:
    """Плоский снимок карты по путям golden-кейсов."""
    out: dict = {
        "pillars.year": chart.year.name,
        "pillars.month": chart.month.name,
        "solar_year": chart.solar_year,
        "month_index": chart.month_index,
    }
    if chart.day is not None:
        out["pillars.day"] = chart.day.name
        out["pillars.hour"] = chart.hour.name
        out["day_shifted"] = chart.day_shifted
    if chart.dayun is not None:
        d = chart.dayun
        out["dayun.direction"] = "順" if d.forward else "逆"
        out["dayun.entry_date"] = d.entry_date.isoformat()
        out["dayun.entry_years"] = d.years
        out["dayun.decade_1"] = d.decades[0]
        out["dayun.decade_2"] = d.decades[1]
    elif chart.dayun_not_computed:
        out["dayun.not_computed"] = chart.dayun_not_computed
    return out


def element_balance(
    chart: BaziChart,
) -> tuple[dict[str, int], dict[str, float], list[str]] | None:
    """§5.7: (`count8`, `weighted`, `hidden_only`) по четырём столпам. `None` — нет полного
    времени (день/час), сумма «8» не собирается. `count8` — 4 ствола + 4 ветви по главному ци;
    `weighted` — стволы ×1,0 + ветви раздают 1,0 скрытым по весам §5.6; `hidden_only` — стихии
    с нулём в `count8`, но присутствующие в скрытых стволах."""
    if chart.day is None or chart.hour is None:
        return None
    count8 = {e: 0 for e in ELEMENTS}
    weighted = {e: 0.0 for e in ELEMENTS}
    for p in (chart.year, chart.month, chart.day, chart.hour):
        count8[stem_element(p.stem)] += 1
        weighted[stem_element(p.stem)] += 1.0
        count8[stem_element(HIDDEN_STEMS[p.branch][0])] += 1  # ветвь по главному ци
        for s, w in hidden_stems(p.branch):
            weighted[stem_element(s)] += w
    weighted = {e: round(v, 4) for e, v in weighted.items()}
    hidden_only = [e for e in ELEMENTS if count8[e] == 0 and weighted[e] > 0]
    return count8, weighted, hidden_only


# §5.11 — сила господина дня: три классических признака (得令/通根/得势). Числовых порогов в
# текстах нет — все бинаризации авторские (Лунора). Уровни корня = позиция в скрытых стволах.
_ROOT_LEVELS = ("main", "middle", "residual")
# пятиступенчатая шкала 旺相休囚死 по r = (стихия месяца − стихия господина) mod 5
_SEASON_STATE = {0: "旺", 4: "相", 1: "休", 2: "囚", 3: "死"}


def day_master_strength(chart: BaziChart) -> dict | None:
    """§5.11: три сигнала силы господина дня + свод «ведущий сезон» 0.2.0. `None` — нет полного
    времени (нужны все четыре столпа). Свод авторский, `can_vote: false` до подписи практика.

    - сезон (得令): стихия главного ци ветви месяца к ГД; поддержка при r ∈ {0 (旺), 4 (相)};
    - корни (通根): скрытый ствол той же стихии, что ГД, в любой ветви; поддержка ⇔ есть корень
      уровня «главный» ИЛИ корней ≥ 2;
    - опора (得势): среди трёх прочих проявленных стволов (год/месяц/час) — той же стихии или
      стихии ресурса (r ∈ {0, 4}); поддержка ⇔ таких ≥ 2."""
    if chart.day is None or chart.hour is None:
        return None
    dm = chart.day.stem
    main_month = HIDDEN_STEMS[chart.month.branch][0]
    r_season = (main_month // 2 - dm // 2) % 5
    season_support = r_season in (0, 4)

    roots: list[tuple[str, str]] = []
    for key, pv in (("year", chart.year), ("month", chart.month),
                    ("day", chart.day), ("hour", chart.hour)):
        for i, (s, _w) in enumerate(hidden_stems(pv.branch)):
            if stem_element(s) == stem_element(dm):
                roots.append((key, _ROOT_LEVELS[i]))
    roots_support = any(lvl == "main" for _, lvl in roots) or len(roots) >= 2

    # §5.11 (ревью движка m-2): опора считается по проявленным стволам год/месяц/час той же
    # стихии или стихии ресурса (r ∈ {0,4}). Возвращаем сами СТВОЛЫ (癸,乙,己…), а не ключи
    # позиций — спека §5.11 перечисляет стволы, и поле называется `stems`.
    support_stems = [STEMS[pv.stem] for key, pv in (("year", chart.year), ("month", chart.month),
                                                    ("hour", chart.hour))
                     if (pv.stem // 2 - dm // 2) % 5 in (0, 4)]
    support = len(support_stems) >= 2

    if season_support and (roots_support or support):
        dm_class = "strong"
    elif not season_support and not roots_support and not support:
        dm_class = "weak"
    else:
        dm_class = "mixed"
    return {
        "day_master": STEMS[dm], "element": stem_element(dm),
        "season_support": season_support, "season_state": _SEASON_STATE[r_season],
        "roots": roots, "roots_support": roots_support,
        "support_stems": support_stems, "support": support,
        "class": dm_class,
    }


def day_master_class_at(dt: datetime, lon: float) -> str | None:
    """Свод силы господина дня (§5.11) на мгновение `dt` — сигнал устойчивости §4.5.
    Столбцы часа/дня (и значит свод) могут сместиться у границы стражи/23:00 в пределах допуска
    времени. `None` — расчёт не дал полного набора. `lat` не нужен (столпы от TST и долготы)."""
    t0 = dt if dt.tzinfo else dt.replace(tzinfo=UTC)
    t = eph.instant(t0)
    sun_lon = eph.body(t, "sun").lon
    m = _month_index(sun_lon)
    solar_year = _solar_year(t0)
    year_p, month_p = _year_month_pillars(sun_lon, solar_year, m)
    tst = eph.true_solar_time(t, lon).tst
    day_p, hour_p, shifted = _day_hour_pillars(tst)
    ch = BaziChart(
        year=year_p, month=month_p, day=day_p, hour=hour_p, dayun=None,
        sun_longitude=sun_lon, tst=tst, solar_year=solar_year, month_index=m,
        day_shifted=shifted, has_time=True, dayun_not_computed=None,
    )
    dms = day_master_strength(ch)
    return dms["class"] if dms else None


def signals(chart: BaziChart) -> list[Result]:
    """Минимальный контракт (решение Антона №5): каждый столп; да-юнь или not_computed."""
    rows: list[Result] = []
    rows.append(Result.computed(
        _rule("pillar.year"), chart.year.name, stability=chart.stability,
        stem=STEMS[chart.year.stem], branch=BRANCHES[chart.year.branch],
        element=chart.year.element, solar_year=chart.solar_year,
    ))
    rows.append(Result.computed(
        _rule("pillar.month"), chart.month.name, stability=chart.stability,
        stem=STEMS[chart.month.stem], branch=BRANCHES[chart.month.branch],
        element=chart.month.element, month_index=chart.month_index,
    ))
    for key, pv in (("pillar.day", chart.day), ("pillar.hour", chart.hour)):
        if pv is None:
            rows.append(Result.missing(_rule(key), "no_birth_time", stability=chart.stability))
        else:
            rows.append(Result.computed(
                _rule(key), pv.name, stability=chart.stability,
                stem=STEMS[pv.stem], branch=BRANCHES[pv.branch], element=pv.element,
            ))
    # §5.6 скрытые стволы каждой присутствующей ветви (день/час — not_computed без времени)
    for key, pv in (("year", chart.year), ("month", chart.month),
                    ("day", chart.day), ("hour", chart.hour)):
        if pv is None:
            rows.append(Result.missing(_rule("hidden_stems"), "no_birth_time",
                                       stability=chart.stability, pillar=key))
            continue
        hs = hidden_stems(pv.branch)
        rows.append(Result.computed(
            _rule("hidden_stems"), "".join(STEMS[s] for s, _ in hs),
            stability=chart.stability, pillar=key, branch=BRANCHES[pv.branch],
            stems=[{"stem": STEMS[s], "element": stem_element(s), "weight": w,
                    "yang": stem_is_yang(s)} for s, w in hs],
        ))
    # §5.7 баланс стихий (нужны все четыре столпа, иначе not_computed)
    bal = element_balance(chart)
    if bal is None:
        for rid in ("elements.count8", "elements.weighted", "elements.hidden_only"):
            rows.append(Result.missing(_rule(rid), "no_birth_time", stability=chart.stability))
    else:
        count8, weighted, hidden_only = bal
        # §5.6/§5.7 (ревью движка B-2): состав «8» (главный ци без весов) и веса скрытых стволов —
        # авторские правила Луноры (в каноне весов нет). method_status=authorial, голос запрещён
        # до подписи практика — иначе авторская бинаризация попадает в консенсус как каноника.
        rows.append(Result.computed(_rule("elements.count8"), count8, stability=chart.stability,
                                    method_status="authorial", can_vote=False))
        rows.append(Result.computed(_rule("elements.weighted"), weighted,
                                    stability=chart.stability,
                                    method_status="authorial", can_vote=False))
        rows.append(Result.computed(_rule("elements.hidden_only"), hidden_only,
                                    stability=chart.stability,
                                    method_status="authorial", can_vote=False))

    # §5.8 десять богов: для проявленных (кроме господина дня) и всех скрытых стволов; плюс
    # командование месяца (бог главного скрытого ствола ветви месяца). Нужен господин дня (день).
    if chart.day is None:
        rows.append(Result.missing(_rule("ten_gods"), "no_birth_time", stability=chart.stability))
        rows.append(Result.missing(_rule("month_command"), "no_birth_time",
                                   stability=chart.stability))
    else:
        dm = chart.day.stem
        for key, pv in (("year", chart.year), ("month", chart.month), ("hour", chart.hour)):
            rows.append(Result.computed(
                _rule("ten_gods"), ten_god(pv.stem, dm), stability=chart.stability,
                position=f"{key}.stem", source="manifest", stem=STEMS[pv.stem],
            ))
        for key, pv in (("year", chart.year), ("month", chart.month),
                        ("day", chart.day), ("hour", chart.hour)):
            for i, (s, w) in enumerate(hidden_stems(pv.branch)):
                rows.append(Result.computed(
                    _rule("ten_gods"), ten_god(s, dm), stability=chart.stability,
                    position=f"{key}.hidden.{i}", source="hidden", stem=STEMS[s], weight=w,
                ))
        main = HIDDEN_STEMS[chart.month.branch][0]
        rows.append(Result.computed(
            _rule("month_command"), ten_god(main, dm), stability=chart.stability,
            stem=STEMS[main], branch=BRANCHES[chart.month.branch],
        ))

    # §5.11 сила господина дня: три сигнала + свод (нужны все четыре столпа)
    dms = day_master_strength(chart)
    if dms is None:
        for rid in ("dm.season", "dm.roots", "dm.support", "dm.class"):
            rows.append(Result.missing(_rule(rid), "no_birth_time", stability=chart.stability))
    else:
        # §5.11 (ревью движка B-2): три признака силы ГД — авторские бинаризации (порогов в
        # каноне нет). method_status=authorial, голос запрещён до подписи практика — основания
        # свода не должны голосовать как каноника, как и сам свод (dm.class — experimental).
        rows.append(Result.computed(
            _rule("dm.season"), dms["season_support"], stability=chart.stability,
            method_status="authorial", can_vote=False,
            state=dms["season_state"], day_master=dms["day_master"], element=dms["element"],
        ))
        rows.append(Result.computed(
            _rule("dm.roots"), dms["roots_support"], stability=chart.stability,
            method_status="authorial", can_vote=False,
            roots=[{"pillar": p, "level": lvl} for p, lvl in dms["roots"]],
        ))
        rows.append(Result.computed(
            _rule("dm.support"), dms["support"], stability=chart.stability,
            method_status="authorial", can_vote=False,
            stems=dms["support_stems"],
        ))
        rows.append(Result.computed(
            _rule("dm.class"), dms["class"], stability="convention",
            method_status="experimental",  # свод «ведущий сезон» — не голосует до подписи практика
            note="can_vote:false, ждёт подписи практика (§5.11)",
            season=dms["season_support"], roots=dms["roots_support"], support=dms["support"],
        ))

    if chart.dayun is not None:
        d = chart.dayun
        rows.append(Result.computed(
            _rule("dayun"), "順" if d.forward else "逆", stability=chart.stability,
            delta_days=d.delta_days, entry_date=d.entry_date.isoformat(),
            age_years=d.years, age_months=d.months, age_days=d.days, decades=d.decades,
        ))
    else:
        rows.append(Result.missing(
            _rule("dayun"), chart.dayun_not_computed or "no_birth_time",
            stability=chart.stability,
        ))
    return rows
