"""Рантайм-сборка полной карты из доказанных движков `lunora.engines.*` (G17-S2e, G17-S2f).

Адаптер: `BirthData` → `ResolvedMoment` (timeplace.resolve с допуском и спорными поясами) →
четыре движка → контракт `calc.types` (форма хранимой карты, API). Каждая время-зависимая
дискретная величина несёт тег `stability` (§4.5), вычисленный на интервале(ах) `ResolvedMoment`
(F01/F03/F05/F11); пол и ФИО проведены в Ба-Цзы (да-юнь) и нумерологию (числа имени, F04).

Рантайм НЕ импортирует оракулы (ADR-001): движки работают поверх `_ephem` (Skyfield, доказан).
"""

from __future__ import annotations

from collections.abc import Callable, Hashable
from datetime import UTC, datetime, timedelta
from datetime import date as _date

from lunora.calc import _ephem as eph
from lunora.calc.stability import stability as _stability
from lunora.calc.types import (
    Angle,
    Aspect,
    BaziPillar,
    BirthData,
    ChineseChart,
    DashaPeriod,
    DayMasterRoot,
    DayMasterStrength,
    DaYun,
    EssentialDignity,
    FullChart,
    HiddenStem,
    HiddenStemsPillar,
    HousePosition,
    Nakshatra,
    NameNumber,
    NumerologyChart,
    NumeroSignal,
    PlanetPosition,
    PythagorasSquare,
    TenGod,
    VedicChart,
    WesternChart,
    Yoga,
)
from lunora.engines import bazi as bazi_engine
from lunora.engines import numerology as num_engine
from lunora.engines import vedic as vedic_engine
from lunora.engines import western as western_engine
from lunora.timeplace.resolve import ResolvedMoment, resolve

_ANIMALS = (
    "Крыса", "Бык", "Тигр", "Кролик", "Дракон", "Змея",
    "Лошадь", "Коза", "Обезьяна", "Петух", "Собака", "Свинья",
)
_YIN_YANG = {True: "Ян", False: "Инь"}
_ELEMENTS = ("Дерево", "Огонь", "Земля", "Металл", "Вода")

Signal = Callable[[datetime], Hashable]


def _moment(data: BirthData) -> ResolvedMoment:
    """Местные дата/время + зона → момент(ы) UTC: допуск по точности, спорные пояса (F01/F02)."""
    return resolve(
        data.birth_date,
        data.birth_time,
        data.timezone,
        tolerance_minutes=data.tolerance_minutes,
        place_id=data.place_id,
        region=data.region,
    )


def _stab(moment: ResolvedMoment, signal: Signal, rate=None) -> tuple[str, list | None]:
    """Тег §4.5 и варианты (только при range/undetermined) для дискретного сигнала."""
    tag, values = _stability(moment, signal, rate)
    return tag, (list(values) if tag != "stable" else None)


def _instant(dt: datetime):
    return eph.instant(dt if dt.tzinfo else dt.replace(tzinfo=UTC))


# ─────────────────────────────── западная ───────────────────────────────


def _western(moment: ResolvedMoment, data: BirthData) -> WesternChart:
    """Продукт собирается из `western.signals()` (сигнальный слой), не ручной проекцией:
    знак/дом тел, углы ASC/MC, куспиды Плацидуса, аспекты; непосчитанное — в `not_computed`."""
    lat, lon = data.lat, data.lon
    ch = western_engine.chart(moment, lat, lon)
    rows = western_engine.signals(ch)
    arate = _asc_rate(lat, lon)
    nc: dict[str, str] = {}

    planets: list[PlanetPosition] = []
    for r in (x for x in rows if x.rule.id == "w.position"):
        d = r.detail
        name = d["body"]
        if name in ("Раху", "Кету"):
            sig = lambda dt, _n=name: western_engine.sign_name(_node_lon(dt, _n))  # noqa: E731
        else:
            sig = lambda dt, _n=name: western_engine.sign_name(  # noqa: E731
                eph.body(_instant(dt), _body_key(_n)).lon)
        tag, values = _stab(moment, sig)
        planets.append(PlanetPosition(
            name=name, longitude=d["longitude"], sign=r.value,
            degree_in_sign=round(d["longitude"] % 30.0, 4), house=d["house_placidus"],
            house_whole=d["house_whole"], stability=tag, values=values,
            retrograde=bool(d["retrograde"]),
        ))

    asc = mc = None
    for rid, is_asc in (("w.angle.asc", True), ("w.angle.mc", False)):
        rr = next(x for x in rows if x.rule.id == rid)
        if not rr.is_computed:
            nc[rid[2:]] = rr.not_computed
            continue
        sig = (lambda dt: western_engine.sign_name(eph.angles(_instant(dt), lat, lon).asc)) \
            if is_asc else \
            (lambda dt: western_engine.sign_name(eph.angles(_instant(dt), lat, lon).mc))
        tag, values = _stab(moment, sig, rate=arate)
        ang = Angle(sign=rr.value, longitude=rr.detail["longitude"], stability=tag, values=values)
        if is_asc:
            asc = ang
        else:
            mc = ang

    houses: list[HousePosition] = []
    houses_nc = None
    cusp_rows = [x for x in rows if x.rule.id == "w.house.cusp"]
    if cusp_rows and cusp_rows[0].is_computed:
        for r in cusp_rows:
            i = r.detail["number"] - 1
            sig = lambda dt, _i=i: _cusp_sign(dt, lat, lon, _i)  # noqa: E731
            tag, values = _stab(moment, sig, rate=arate)
            houses.append(HousePosition(number=r.detail["number"], longitude=r.detail["longitude"],
                                        sign=r.value, stability=tag, values=values))
    else:
        houses_nc = cusp_rows[0].not_computed if cusp_rows else "no_birth_time"
        nc["house.cusp"] = houses_nc

    # B-6 (§4.5): устойчивость каждого аспекта по итоговому предикату — аспект, который
    # образуется/разрывается в пределах допуска времени, помечается range, а не выдаётся
    # как установленный. Луна медленнее знаковой границы, но у края орба может пройти точку.
    _atag, akey_configs = _stab(moment, lambda dt: western_engine.aspect_keys_at(dt, lat, lon))
    center_keys = {(a.a, a.b, a.type) for a in ch.aspects}
    stable_keys = (center_keys if akey_configs is None
                   else set.intersection(*(set(c) for c in akey_configs)))
    aspects = [
        Aspect(planet1=a.a, planet2=a.b, aspect_type=a.type, angle=a.angle, orb=a.orb,
               stability="stable" if (a.a, a.b, a.type) in stable_keys else "range")
        for a in ch.aspects
    ]

    # секта (§3.2) и эссенциальные баллы (§3.4) — из сигнального слоя, без ручной проекции
    sect = None
    sect_stability = "stable"
    sect_row = next((x for x in rows if x.rule.id == "w.sect"), None)
    if sect_row is not None:
        if sect_row.is_computed:
            sect = sect_row.value
            # M-1 (ревью движка): устойчивость секты — общим механизмом `_stab` (все гипотезы
            # смещения + бисекция по интервалу), а не по двум краям основной гипотезы. Секта у
            # горизонта может смениться внутри допуска; тогда `range`, как и у всех сигналов.
            sect_stability, _ = _stab(
                moment, lambda dt: western_engine.sect_at(dt, lat, lon), rate=arate)
        else:
            nc["sect"] = sect_row.not_computed
    dignities = [
        _dignity(r)
        for r in rows if r.rule.id == "w.dignity.essential_own" and r.is_computed
    ]

    return WesternChart(
        planets=planets, houses=houses, aspects=aspects, asc=asc, mc=mc,
        sect=sect, sect_stability=sect_stability, dignities=dignities,
        houses_not_computed=houses_nc, not_computed=nc,
    )


def _cusp_sign(dt: datetime, lat: float, lon: float, i: int) -> str:
    ang = eph.angles(_instant(dt), lat, lon)
    pl = eph.placidus(ang.ramc, lat, ang.obliquity)
    c = pl[i] if not isinstance(pl, eph.NotComputed) else ang.asc
    return western_engine.sign_name(c)


def _body_key(ru: str) -> str:
    for key, name in western_engine._BODY_NAMES:
        if name == ru:
            return key
    return "sun"


def _node_lon(dt: datetime, which: str) -> float:
    node = eph.true_node(_instant(dt))
    return node if which == "Раху" else eph.south_node(node)


def _asc_rate(lat: float, lon: float):
    def rate(dt: datetime) -> float:
        a0 = eph.angles(_instant(dt), lat, lon).asc
        a1 = eph.angles(_instant(dt + timedelta(seconds=5)), lat, lon).asc
        return abs(((a1 - a0 + 180.0) % 360.0) - 180.0) / 5.0  # °/сек
    return rate


def _dignity(r) -> EssentialDignity:
    """Эссенциальный балл (§3.4) из сигнала `w.dignity.essential_own` в продукт.

    m-1 (ревью движка): при `range` (секта неизвестна/неустойчива) движок кладёт в detail
    `day_*`/`night_*`, а не `peregrine`/`components` — раньше сборка читала отсутствующие ключи
    и теряла разбор. Теперь состав обоих вариантов сохраняется, `peregrine` = перегрин хотя бы
    в одной секте."""
    d = r.detail
    if r.stability == "range":
        day_c = dict(d.get("day_components", {}))
        night_c = dict(d.get("night_components", {}))
        return EssentialDignity(
            name=d["body"], value=r.value, stability="range",
            peregrine=bool(d.get("day_peregrine") or d.get("night_peregrine")),
            components={**night_c, **day_c}, day_components=day_c, night_components=night_c,
        )
    return EssentialDignity(
        name=d["body"], value=r.value, stability=r.stability,
        peregrine=bool(d.get("peregrine")), components=dict(d.get("components", {})),
    )


# ─────────────────────────────── ведическая ───────────────────────────────


def _vedic(moment: ResolvedMoment, data: BirthData,
           as_of_date: _date | None = None) -> VedicChart:
    """Продукт из `vedic.signals()`: раши/накшатра/пада грах, бхава, D9/D10, лагна, активная
    даша; непосчитанное (нет времени ИЛИ нет даты расчёта) — явный `not_computed`.

    §1.4: `as_of_date` (дата расчёта) приходит параметром; движок не читает часы."""
    lat, lon = data.lat, data.lon
    ch = vedic_engine.chart(moment, lat, lon, now=as_of_date)
    rows = vedic_engine.signals(ch)
    nc: dict[str, str] = {}

    rashi_rows = [x for x in rows if x.rule.id == "v.rashi"]
    dig = {r.detail["body"]: r.value
           for r in rows if r.rule.id == "v.dignity" and r.is_computed}
    planets: list[PlanetPosition] = []
    nakshatra = None
    lagna_sign = lagna_stab = None
    lagna_vals = None
    lagna_stab = "stable"
    # M1 (§1.5, решение Антона 2026-11-29 «вариант B»): без времени рождения пада/D9/D10 —
    # not_computed ТАМ, ГДЕ значение плывёт за сутки (быстрые грахи: Луна и т.п.); у медленных
    # грах (D9 Сатурна однозначен) значение сохраняется. Критерий «плывёт» = тег устойчивости
    # по суткам ≠ stable (гипотеза без времени охватывает сутки целиком). «Недостоверное под
    # видом посчитанного не отдаём» — не range с выдуманным значением, а явный not_computed.
    no_time = moment.local_time is None
    for r in rashi_rows:
        d = r.detail
        body = d["body"]
        if body == "Лагна":
            lagna_sign = r.value
            sig = lambda dt: vedic_engine.RASHIS[  # noqa: E731
                vedic_engine.rashi_index(eph.sidereal(eph.angles(_instant(dt), lat, lon).asc,
                                                       _instant(dt)))]
            lagna_stab, lagna_vals = _stab(moment, sig, rate=_asc_rate(lat, lon))
            continue
        sig = lambda dt, _n=body: vedic_engine.RASHIS[  # noqa: E731
            vedic_engine.rashi_index(_vedic_lon(dt, _n))]
        tag, values = _stab(moment, sig)
        # B-6 (§4.5): варги D9/D10 — отдельная устойчивость (деление 3°20′/3° мельче раши,
        # варга может смениться в допуске времени при стабильном знаке).
        nav_sig = lambda dt, _n=body: vedic_engine.RASHIS[  # noqa: E731
            vedic_engine.navamsa_sign(_vedic_lon(dt, _n))]
        das_sig = lambda dt, _n=body: vedic_engine.RASHIS[  # noqa: E731
            vedic_engine.dashamsa_sign(_vedic_lon(dt, _n))]
        nav_tag, _ = _stab(moment, nav_sig)
        das_tag, _ = _stab(moment, das_sig)
        # M1 вариант B: без времени, если варга плывёт за сутки → not_computed (не range).
        nav_nc = no_time and nav_tag != "stable"
        das_nc = no_time and das_tag != "stable"
        if nav_nc:
            nc[f"grahas.{body}.navamsa"] = "no_birth_time"
        if das_nc:
            nc[f"grahas.{body}.dashamsa"] = "no_birth_time"
        planets.append(PlanetPosition(
            name=body, longitude=d["longitude"], sign=r.value,
            degree_in_sign=round(d["longitude"] % 30.0, 4), house=d["bhava"],
            stability=tag, values=values, near_boundary=(r.stability == "range"),
            navamsa=None if nav_nc else d["navamsa"],
            dashamsa=None if das_nc else d["dashamsa"],
            navamsa_stability=nav_tag, dashamsa_stability=das_tag,
            retrograde=bool(d["retrograde"]), dignity=dig.get(body),
        ))
        if body == "Чандра":
            nsig = lambda dt: vedic_engine.NAKSHATRAS[  # noqa: E731
                vedic_engine.nakshatra_index(_vedic_lon(dt, "Чандра"))]
            ntag, _ = _stab(moment, nsig)
            # пада (3°20′) мельче накшатры: без времени Луна проходит несколько пад за сутки →
            # пада not_computed; сама накшатра Луны остаётся (с пометкой range, §1.5).
            psig = lambda dt: vedic_engine.pada(_vedic_lon(dt, "Чандра"))  # noqa: E731
            ptag, _ = _stab(moment, psig)
            pada_nc = no_time and ptag != "stable"
            if pada_nc:
                nc["moon.pada"] = "no_birth_time"
            lord = vedic_engine.nakshatra_lord(vedic_engine.nakshatra_index(d["longitude"]))
            nakshatra = Nakshatra(name=d["nakshatra"], pada=None if pada_nc else d["pada"],
                                  lord=lord, stability=ntag,
                                  near_boundary=(r.stability == "range"))

    active_maha = active_antara = None
    dasha_nc = None
    dasha_row = next((x for x in rows if x.rule.id == "v.dasha.vimshottari"), None)
    if dasha_row is not None and dasha_row.is_computed:
        active_maha = dasha_row.value
        active_antara = dasha_row.detail.get("antara")
    elif dasha_row is not None:
        dasha_nc = dasha_row.not_computed
        nc["dasha.vimshottari"] = dasha_nc

    dasha_periods = [
        DashaPeriod(planet=p.lord, start_year=round(_year_frac(p.start), 2),
                    end_year=round(_year_frac(p.end), 2),
                    years=round((p.end - p.start).days / 365.25, 1))
        for p in ch.mahadashas
    ]
    dasha_stab = nakshatra.stability if nakshatra is not None else "stable"

    # §4.6 йоги (детектор I): computed → в карту; no_birth_time → явный not_computed.
    # B-6 (§4.5): устойчивость йоги по итоговому предикату — йога, появляющаяся/исчезающая
    # в пределах допуска времени (лагна у быстрого асцендента смещает кендру), помечается
    # range, а не выдаётся как установленная.
    yoga_list: list[Yoga] = []
    yoga_rows = [r for r in rows if r.rule.id == "v.yoga"]
    computed_yogas = [r for r in yoga_rows if r.is_computed]
    if yoga_rows and not computed_yogas:
        nc["yoga"] = yoga_rows[0].not_computed
    elif computed_yogas:
        _ytag, yname_configs = _stab(
            moment, lambda dt: vedic_engine.yoga_names_at(dt, lat, lon), rate=_asc_rate(lat, lon))
        stable_names = (None if yname_configs is None
                        else set.intersection(*(set(c) for c in yname_configs)))
        for r in computed_yogas:
            ytag = "stable" if (stable_names is None or r.value in stable_names) else "range"
            yoga_list.append(Yoga(
                name=r.value, family=r.detail.get("family", ""),
                givers=list(r.detail.get("givers", [])), rule=r.detail.get("condition", ""),
                stability=ytag,
            ))

    return VedicChart(
        planets=planets, yogas=yoga_list, ayanamsha=round(ch.ayanamsha, 4),
        moon_nakshatra=nakshatra,
        dasha_periods=dasha_periods, dasha_stability=dasha_stab,
        active_maha=active_maha, active_antara=active_antara,
        lagna_sign=lagna_sign, lagna_stability=lagna_stab, lagna_values=lagna_vals,
        dasha_not_computed=dasha_nc, not_computed=nc,
    )


def _vedic_lon(dt: datetime, graha: str) -> float:
    t = _instant(dt)
    if graha == "Раху":
        return eph.sidereal(eph.mean_node(t), t)
    if graha == "Кету":
        return (eph.sidereal(eph.mean_node(t), t) + 180.0) % 360.0
    key = next((k for k, ru in vedic_engine._GRAHA_NAMES if ru == graha), "sun")
    return eph.sidereal(eph.body_geometric(t, key).lon, t)


def _year_frac(d: _date) -> float:
    return d.year + (d - _date(d.year, 1, 1)).days / 365.25


# ─────────────────────────────── Ба-Цзы ───────────────────────────────


def _bazi_year_month(dt: datetime) -> tuple[str, str]:
    t = _instant(dt)
    sun_lon = eph.body(t, "sun").lon
    m = bazi_engine._month_index(sun_lon)
    solar_year = bazi_engine._solar_year(dt if dt.tzinfo else dt.replace(tzinfo=UTC))
    y, mo = bazi_engine._year_month_pillars(sun_lon, solar_year, m)
    return y.name, mo.name


def _bazi_day_hour(dt: datetime, lon: float) -> tuple[str, str]:
    t = _instant(dt)
    tst = eph.true_solar_time(t, lon).tst
    d, h, _ = bazi_engine._day_hour_pillars(tst)
    return d.name, h.name


def _pillar(p, moment: ResolvedMoment, signal: Signal) -> BaziPillar | None:
    if p is None:
        return None
    tag, values = _stab(moment, signal)
    return BaziPillar(
        stem=bazi_engine.STEMS[p.stem], branch=bazi_engine.BRANCHES[p.branch],
        element=p.element, yin_yang=_YIN_YANG[p.yang], animal=_ANIMALS[p.branch],
        stability=tag, values=values,
    )


def _chinese(moment: ResolvedMoment, data: BirthData) -> ChineseChart:
    lon = data.lon
    ch = bazi_engine.chart(moment, data.lat, lon, sex=data.sex)

    year = _pillar(ch.year, moment, lambda dt: _bazi_year_month(dt)[0])
    month = _pillar(ch.month, moment, lambda dt: _bazi_year_month(dt)[1])
    day = _pillar(ch.day, moment, lambda dt: _bazi_day_hour(dt, lon)[0])
    hour = _pillar(ch.hour, moment, lambda dt: _bazi_day_hour(dt, lon)[1])
    pillars_nc = None if ch.has_time else "no_birth_time"

    counts = {e: 0 for e in _ELEMENTS}
    for p in (ch.year, ch.month, ch.day, ch.hour):
        if p is not None:
            counts[p.element] += 1

    day_master = day_master_element = day_master_yin_yang = ""
    if ch.day is not None:
        day_master = bazi_engine.STEMS[ch.day.stem]
        day_master_element = ch.day.element
        day_master_yin_yang = _YIN_YANG[ch.day.yang]

    dayun = None
    if ch.dayun is not None:
        d = ch.dayun
        dayun = DaYun(direction="順" if d.forward else "逆", entry_date=d.entry_date.isoformat(),
                      entry_years=d.years, decades=list(d.decades))

    # сигнальный слой считаем один раз: из него — манифест непосчитанного (анти-F04),
    # скрытые стволы (§5.6) и баланс стихий (§5.7)
    sig = bazi_engine.signals(ch)
    nc = {r.rule.id[3:]: r.not_computed for r in sig if not r.is_computed}
    hidden = [
        HiddenStemsPillar(
            pillar=r.detail["pillar"], branch=r.detail["branch"],
            stems=[HiddenStem(**s) for s in r.detail["stems"]],
        )
        for r in sig if r.rule.id == "bz.hidden_stems" and r.is_computed
    ]
    bal = bazi_engine.element_balance(ch)
    count8, weighted, hidden_only = bal if bal is not None else ({}, {}, [])
    ten_gods = [
        TenGod(position=r.detail["position"], source=r.detail["source"],
               stem=r.detail["stem"], god=r.value, weight=r.detail.get("weight"))
        for r in sig if r.rule.id == "bz.ten_gods" and r.is_computed
    ]
    month_command = next(
        (r.value for r in sig if r.rule.id == "bz.month_command" and r.is_computed), "")

    # §5.11 сила ГД: собираем из четырёх сигналов bz.dm.* (есть только при полном времени)
    dm_strength = None
    cls_row = next((r for r in sig if r.rule.id == "bz.dm.class" and r.is_computed), None)
    if cls_row is not None:
        season_row = next(r for r in sig if r.rule.id == "bz.dm.season")
        roots_row = next(r for r in sig if r.rule.id == "bz.dm.roots")
        support_row = next(r for r in sig if r.rule.id == "bz.dm.support")
        # B-6 (§4.5): устойчивость свода по итоговому предикату — у границы стражи/23:00 столп
        # часа/дня сместится в допуске времени, и свод силы ГД может сменить класс.
        dm_tag, _ = _stab(moment, lambda dt: bazi_engine.day_master_class_at(dt, lon))
        dm_strength = DayMasterStrength(
            season_support=season_row.value, season_state=season_row.detail["state"],
            roots=[DayMasterRoot(pillar=x["pillar"], level=x["level"])
                   for x in roots_row.detail["roots"]],
            roots_support=roots_row.value, support_stems=list(support_row.detail["stems"]),
            support=support_row.value, strength_class=cls_row.value,
            can_vote=cls_row.can_vote, method_status=cls_row.method_status,
            stability=dm_tag,
        )

    return ChineseChart(
        year_pillar=year, month_pillar=month, day_pillar=day, hour_pillar=hour,
        day_master=day_master, day_master_element=day_master_element,
        day_master_yin_yang=day_master_yin_yang, year_animal=_ANIMALS[ch.year.branch],
        visible_stem_counts=counts, hidden_stems=hidden, element_count8=count8,
        element_weighted=weighted, elements_hidden_only=hidden_only,
        ten_gods=ten_gods, month_command=month_command, dm_strength=dm_strength, dayun=dayun,
        dayun_not_computed=ch.dayun_not_computed, pillars_not_computed=pillars_nc,
        not_computed=nc,
    )


# ─────────────────────────────── нумерология ───────────────────────────────


def _num_cell(res) -> NameNumber:
    if res is None:
        return NameNumber(not_computed="no_name")
    if res.is_computed:
        return NameNumber(value=res.value)
    return NameNumber(not_computed=res.not_computed)


def _numerology(data: BirthData) -> NumerologyChart:
    try:
        res = num_engine.calculate(
            birth_date=data.birth_date, name_birth=data.full_name,
            name_current=data.name_current,
        )
        name_supported = True
    except num_engine.NumerologyInputError as exc:
        # F04/F09: латиница или смешанный алфавит ФИО — контур имени не считается (В-1)
        if exc.code not in ("latin_not_supported", "mixed_script", "unsupported_letter",
                            "invalid_character", "empty_name_part"):
            raise
        res = num_engine.calculate(birth_date=data.birth_date)
        name_supported = False

    life_path = res["LIFE_PATH"].value if "LIFE_PATH" in res else 0
    birthday = res["BIRTHDAY"].value if "BIRTHDAY" in res else 0

    square = None
    square_nc = None
    cells_res = res.values.get("CELLS")
    if cells_res is not None and cells_res.is_computed:
        cells_list = cells_res.value
        cells = {k: cells_list[k - 1] for k in range(1, 10)}
        work = res["WORK"].value if "WORK" in res else (0, 0, 0, 0)
        pm = res.values.get("PSYCHOMATRIX")
        era = pm.detail.get("era", "classic") if pm is not None else "classic"
        # оверлей потенциалов 2000+ (Александров, стр. 51–55) — возможности, не единый квадрат
        pot = res.values.get("POTENTIALS")
        threshold = lines_opt = None
        if pot is not None and pot.is_computed:
            threshold = pot.value["threshold"]
            lines_opt = list(pot.value["qualifying"])
        square = PythagorasSquare(
            cells=cells, working_numbers=tuple(work), era=era,
            potential_threshold=threshold, potential_lines=lines_opt or [],
        )
    elif cells_res is not None:
        square_nc = cells_res.not_computed

    name_numbers: dict[str, NameNumber] = {}
    for store, key in (("expression", "EXPRESSION"), ("heart", "HEART"),
                       ("persona", "PERSONA"), ("maturity", "MATURITY")):
        if not name_supported and key != "MATURITY":
            name_numbers[store] = NameNumber(not_computed="name_not_supported")
        else:
            name_numbers[store] = _num_cell(res.values.get(key))

    name_change = None
    nc_res = res.values.get("NAME_CHANGE")
    if nc_res is not None and nc_res.is_computed:
        name_change = {"delta": nc_res.value, "changed": nc_res.detail.get("changed", False)}

    # явный манифест непосчитанного (квадрат после 2000; числа имени без значения) — анти-F04
    nc: dict[str, str] = {}
    if square_nc is not None:
        nc["square"] = square_nc
    for store, cell in name_numbers.items():
        if cell.not_computed is not None:
            nc[f"name.{store}"] = cell.not_computed

    # канонический носитель (B-03/M-11): каждый сигнал движка в продукте, ничего не теряется молча
    num_signals = [
        NumeroSignal(
            rule_id=r.rule.id, value=(r.value if r.is_computed else None),
            stability=r.stability, not_computed=r.not_computed,
            can_vote=r.can_vote, method_status=r.method_status,
        )
        for r in num_engine.signals(res)
    ]

    return NumerologyChart(
        life_path=life_path or 0, birthday_number=birthday or 0,
        pythagoras=square, square_not_computed=square_nc,
        name_numbers=name_numbers, name_change=name_change,
        signals=num_signals, not_computed=nc,
    )


def resolve_moment(data: BirthData) -> ResolvedMoment:
    """Публичный доступ к разрешённому моменту (для провенанса CalculationRun, F07)."""
    return _moment(data)


def provenance(data: BirthData, moment: ResolvedMoment) -> dict:
    """Полное происхождение входа карты (F07): пояс, точность, место, UTC-гипотезы, версии."""
    return {
        "zone_id": data.timezone,
        "precision": data.precision.value,
        "tolerance_minutes": data.tolerance_minutes,
        "place_id": data.place_id,
        "region": data.region,
        "dispute_id": moment.provenance.get("dispute_id"),
        "tz_build": moment.provenance.get("tz_build"),
        "utc_hypotheses": [
            {
                "utc_start": h.utc_start.isoformat(),
                "utc_end": h.utc_end.isoformat(),
                "offset_minutes": int(h.utc_offset.total_seconds() // 60),
                "weight": h.weight,
                "reason": h.reason,
            }
            for h in moment.hypotheses
        ],
        "ephemeris": eph.versions(),
        "engine_versions": {
            "western": western_engine.RULES_VERSION,
            "vedic": vedic_engine.RULES_VERSION,
            "bazi": bazi_engine.RULES_VERSION,
            "numerology": num_engine.RULES_VERSION,
        },
    }


def calculate(
    data: BirthData, moment: ResolvedMoment | None = None, *,
    as_of_date: _date | None = None,
) -> FullChart:
    """Полная карта по всем четырём системам из доказанных движков `lunora.engines.*`.

    §1.4 (детерминизм): `as_of_date` — дата расчёта активной даши/периодов. Приходит
    параметром от границы (API/CLI), а не из часов движка. Без неё активная даша
    оформляется явным `not_computed:no_as_of_date` (последовательность МД считается всегда).
    """
    moment = moment or _moment(data)
    return FullChart(
        western=_western(moment, data),
        vedic=_vedic(moment, data, as_of_date),
        chinese=_chinese(moment, data),
        numerology=_numerology(data),
    )
