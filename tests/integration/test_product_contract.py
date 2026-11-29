"""Сторож продуктового контракта карты (G17-S2f, корневая задача): продуктовая проекция
`calculate(BirthData)` НЕ теряет доказанных движком величин — каждый технический сигнал
`engines.*.signals()` либо выведен в карту, либо помечен явным `not_computed` (анти-F04).

Плюс golden-проверки самой продуктовой проекции (ASC/MC, дома по цельным знакам, D9/D10,
активные даши, да-юнь, контур имени) на эталонной карте 15.03.1990 14:30 Москва.
"""

from datetime import date, time

from lunora.calc.engine import calculate
from lunora.calc.types import BirthData
from lunora.calc.types import BirthTimePrecision as P
from lunora.engines import bazi as bz
from lunora.engines import numerology as num_engine
from lunora.engines import vedic as vd
from lunora.engines import western as we
from lunora.engines.numerology import FullName
from lunora.timeplace.resolve import resolve

FN = FullName("Куликов", "Роман", "Николаевич")
# §1.4: дата расчёта активной даши приходит параметром (не из часов). Фиксируем для golden.
AS_OF = date(2026, 1, 1)
BIRTH = BirthData(
    birth_date=date(1990, 3, 15), birth_time=time(14, 30), precision=P.EXACT,
    lat=55.7558, lon=37.6173, timezone="Europe/Moscow", sex="m", full_name=FN, name="Роман",
)


def _moment(b: BirthData):
    return resolve(b.birth_date, b.birth_time, b.timezone, tolerance_minutes=b.tolerance_minutes)


# ───────────────────────── сторож покрытия: продукт ⊇ сигналы ─────────────────────────


def _western_covered(chart) -> set[str]:
    cov = {"w.aspect"} if chart.aspects else set()
    if chart.planets:
        cov.add("w.position")
    if chart.asc is not None:
        cov.add("w.angle.asc")
    if chart.mc is not None:
        cov.add("w.angle.mc")
    if chart.houses:
        cov.add("w.house.cusp")
    if chart.sect is not None:
        cov.add("w.sect")
    if chart.dignities:
        cov.add("w.dignity.essential_own")
    cov |= {f"w.{k}" for k in chart.not_computed}
    return cov


def test_western_product_covers_every_signal():
    we_chart = we.chart(_moment(BIRTH), BIRTH.lat, BIRTH.lon)
    techniques = {r.rule.id for r in we.signals(we_chart)}
    product = calculate(BIRTH).western
    missing = techniques - _western_covered(product)
    assert not missing, f"западные сигналы потеряны в продукте: {missing}"


def _vedic_covered(chart) -> set[str]:
    cov = set()
    if chart.planets or chart.lagna_sign:
        cov.add("v.rashi")
    if chart.active_maha is not None or "dasha.vimshottari" in chart.not_computed:
        cov.add("v.dasha.vimshottari")
    if any(p.dignity for p in chart.planets):
        cov.add("v.dignity")
    if chart.yogas:
        cov.add("v.yoga")
    cov |= {f"v.{k}" for k in chart.not_computed}
    return cov


def test_vedic_product_covers_every_signal():
    vd_chart = vd.chart(_moment(BIRTH), BIRTH.lat, BIRTH.lon)
    techniques = {r.rule.id for r in vd.signals(vd_chart)}
    product = calculate(BIRTH).vedic
    missing = techniques - _vedic_covered(product)
    assert not missing, f"ведические сигналы потеряны в продукте: {missing}"


def _bazi_covered(chart) -> set[str]:
    cov = set()
    pillars = (
        ("bz.pillar.year", chart.year_pillar), ("bz.pillar.month", chart.month_pillar),
        ("bz.pillar.day", chart.day_pillar), ("bz.pillar.hour", chart.hour_pillar),
    )
    for key, pillar in pillars:
        if pillar is not None:
            cov.add(key)
    if chart.dayun is not None:
        cov.add("bz.dayun")
    if chart.hidden_stems:
        cov.add("bz.hidden_stems")
    if chart.element_count8:
        cov |= {"bz.elements.count8", "bz.elements.weighted", "bz.elements.hidden_only"}
    if chart.ten_gods:
        cov.add("bz.ten_gods")
    if chart.month_command:
        cov.add("bz.month_command")
    if chart.dm_strength is not None:
        cov |= {"bz.dm.season", "bz.dm.roots", "bz.dm.support", "bz.dm.class"}
    cov |= {f"bz.{k}" for k in chart.not_computed}
    return cov


def test_bazi_product_covers_every_signal():
    bz_chart = bz.chart(_moment(BIRTH), BIRTH.lat, BIRTH.lon, sex=BIRTH.sex)
    techniques = {r.rule.id for r in bz.signals(bz_chart)}
    product = calculate(BIRTH).chinese
    missing = techniques - _bazi_covered(product)
    assert not missing, f"сигналы Ба-Цзы потеряны в продукте: {missing}"


# ──────────── сверка ЗНАЧЕНИЙ, а не только ID правил (ревью S4-2 B-3/M-12) ────────────
# Старый сторож сравнивал множества ID: выброс 1 из N повторяющихся сигналов (планета, аспект,
# достоинство, столп) или подмена значения проходили незамеченными. Ниже — сверка по телу сигнала.


def _by_body(signals, rule_id: str) -> dict:
    return {r.detail["body"]: r.value for r in signals
            if r.rule.id == rule_id and r.is_computed and "body" in r.detail}


def test_western_values_reach_product_by_body():
    chart = we.chart(_moment(BIRTH), BIRTH.lat, BIRTH.lon)
    sig = we.signals(chart)
    product = calculate(BIRTH).western
    # знак каждой планеты сверяем поимённо — ни одна не потеряна и не искажена
    pos = _by_body(sig, "w.position")
    prod_pos = {p.name: p.sign for p in product.planets}
    assert prod_pos == pos, f"позиции планет в продукте ≠ сигналам: {pos} vs {prod_pos}"
    # эссенциальные достоинства — поимённо
    dig = _by_body(sig, "w.dignity.essential_own")
    prod_dig = {d.name: d.value for d in product.dignities}
    assert prod_dig == dig, f"достоинства в продукте ≠ сигналам: {dig} vs {prod_dig}"
    # аспекты: число совпадает (ни один не выброшен)
    n_aspect = sum(1 for r in sig if r.rule.id == "w.aspect" and r.is_computed)
    assert len(product.aspects) == n_aspect


def test_vedic_values_reach_product_by_body():
    chart = vd.chart(_moment(BIRTH), BIRTH.lat, BIRTH.lon)
    sig = vd.signals(chart)
    product = calculate(BIRTH).vedic
    rashi = _by_body(sig, "v.rashi")
    rashi.pop("Лагна", None)  # лагна — отдельное поле продукта
    prod_rashi = {p.name: p.sign for p in product.planets}
    assert prod_rashi == rashi, f"раши грах в продукте ≠ сигналам: {rashi} vs {prod_rashi}"
    dig = _by_body(sig, "v.dignity")
    prod_dig = {p.name: p.dignity for p in product.planets if p.dignity}
    assert prod_dig == dig, f"достоинства грах в продукте ≠ сигналам: {dig} vs {prod_dig}"


def test_bazi_pillar_values_reach_product():
    chart = bz.chart(_moment(BIRTH), BIRTH.lat, BIRTH.lon, sex=BIRTH.sex)
    sig = {r.rule.id: r.value for r in bz.signals(chart) if r.is_computed}
    product = calculate(BIRTH).chinese

    def _name(p):
        return p.stem + p.branch

    assert _name(product.year_pillar) == sig["bz.pillar.year"]
    assert _name(product.month_pillar) == sig["bz.pillar.month"]
    assert _name(product.day_pillar) == sig["bz.pillar.day"]
    assert _name(product.hour_pillar) == sig["bz.pillar.hour"]
    # десять богов: ни один не потерян
    n_gods = sum(1 for r in bz.signals(chart) if r.rule.id == "bz.ten_gods" and r.is_computed)
    assert len(product.ten_gods) == n_gods


def _numerology_covered(chart) -> set[str]:
    return {s.rule_id for s in chart.signals}


def test_numerology_product_covers_every_signal():
    # B-03: нумерология теперь в контракте — каждый сигнал движка несётся в продукт
    res = num_engine.calculate(birth_date=BIRTH.birth_date, name_birth=FN)
    techniques = {r.rule.id for r in num_engine.signals(res)}
    product = calculate(BIRTH).numerology
    missing = techniques - _numerology_covered(product)
    assert not missing, f"нумерологические сигналы потеряны в продукте: {missing}"
    # значения совпадают с сигналами (не только ID)
    sig_val = {r.rule.id: r.value for r in num_engine.signals(res) if r.is_computed}
    prod_val = {s.rule_id: s.value for s in product.signals if s.not_computed is None}
    assert prod_val == sig_val, "значения нумерологии в продукте разошлись с сигналами"


def test_experimental_rule_cannot_vote():
    # B-03: свод силы ГД — experimental, голосовать не может ни на уровне сигнала, ни в продукте
    chart = bz.chart(_moment(BIRTH), BIRTH.lat, BIRTH.lon, sex=BIRTH.sex)
    cls_row = next(r for r in bz.signals(chart) if r.rule.id == "bz.dm.class")
    assert cls_row.method_status == "experimental"
    assert cls_row.can_vote is False
    dm = calculate(BIRTH).chinese.dm_strength
    assert dm is not None and dm.can_vote is False and dm.method_status == "experimental"


def test_no_time_losses_are_explicit_not_computed():
    # без времени ASC/MC/куспиды/день-час/да-юнь/активная даша — явный not_computed, не пропуск
    b = BirthData(birth_date=date(1990, 3, 15), birth_time=None, precision=P.UNKNOWN,
                  lat=55.7558, lon=37.6173, timezone="Europe/Moscow", sex="m", full_name=FN)
    c = calculate(b)
    assert c.western.not_computed["angle.asc"] == "no_birth_time"
    assert c.western.not_computed["house.cusp"] == "no_birth_time"
    assert c.vedic.not_computed["dasha.vimshottari"] == "no_birth_time"
    assert c.chinese.not_computed["pillar.day"] == "no_birth_time"
    assert c.chinese.not_computed["dayun"] == "no_birth_time"


def test_vedic_no_time_pada_varga_not_computed_per_planet():
    # M1 (§1.5, вариант B): без времени пада/D9/D10 — not_computed ТАМ, где значение плывёт за
    # сутки (Луна ~12°/сут → несколько пад/варг), а у медленных грах (D9 однозначен) сохраняются.
    b = BirthData(birth_date=date(1990, 3, 15), birth_time=None, precision=P.UNKNOWN,
                  lat=55.7558, lon=37.6173, timezone="Europe/Moscow", sex="m", full_name=FN)
    v = calculate(b).vedic
    chandra = next(p for p in v.planets if p.name == "Чандра")
    # Луна: варги и пада не выдаются как посчитанные — явный not_computed, не выдуманное значение
    assert chandra.navamsa is None and chandra.dashamsa is None
    assert v.not_computed["grahas.Чандра.navamsa"] == "no_birth_time"
    assert v.not_computed["grahas.Чандра.dashamsa"] == "no_birth_time"
    assert v.moon_nakshatra.pada is None
    assert v.not_computed["moon.pada"] == "no_birth_time"
    # накшатра Луны при этом ОСТАЁТСЯ (§1.5: считается, пусть и неточно) — не воздержание
    assert v.moon_nakshatra.name
    # вариант B (не «всё подряд»): хотя бы у одной медленной грахи навамса сохранена
    assert any(p.navamsa is not None for p in v.planets), \
        [(p.name, p.navamsa) for p in v.planets]


def test_vedic_exact_time_varga_pada_present():
    # контроль: при точном времени пада/D9/D10 посчитаны (не None), not_computed пуст по ним
    v = calculate(BIRTH, as_of_date=AS_OF).vedic
    chandra = next(p for p in v.planets if p.name == "Чандра")
    assert chandra.navamsa is not None and chandra.dashamsa is not None
    assert v.moon_nakshatra.pada is not None
    assert "moon.pada" not in v.not_computed


def test_conditional_yoga_inherits_range():
    # B-6 (§4.5): при неточном времени (±60 мин) асцендент смещает кендру → йога Ручака
    # появляется/исчезает в пределах допуска. Та же йога помечается range, а не выдаётся
    # как установленная (ложная определённость производного сигнала).
    exact = BIRTH  # precision EXACT (допуск 0)
    fuzzy = BirthData(
        birth_date=date(1990, 3, 15), birth_time=time(14, 30), precision=P.APPROXIMATE_60,
        lat=55.7558, lon=37.6173, timezone="Europe/Moscow", sex="m", full_name=FN, name="Роман")
    ye = {y.name: y.stability for y in calculate(exact, as_of_date=AS_OF).vedic.yogas}
    yf = {y.name: y.stability for y in calculate(fuzzy, as_of_date=AS_OF).vedic.yogas}
    assert ye.get("Ruchaka") == "stable", ye     # точное время — йога установлена
    assert yf.get("Ruchaka") == "range", yf       # неточное — та же йога помечена нестабильной


def test_aspects_have_stability_and_no_false_range_on_exact():
    # B-6: на точном времени аспекты не получают ложный range; поле устойчивости присутствует
    c = calculate(BIRTH, as_of_date=AS_OF).western
    assert c.aspects
    assert all(a.stability == "stable" for a in c.aspects), \
        [(a.planet1, a.planet2, a.stability) for a in c.aspects]


def test_derived_stability_signals_return_frozensets():
    # сигналы устойчивости производных — хешируемые множества (контракт stability())
    m = _moment(BIRTH)
    dt = m.hypotheses[0].utc_start
    assert isinstance(vd.yoga_names_at(dt, BIRTH.lat, BIRTH.lon), frozenset)
    assert isinstance(we.aspect_keys_at(dt, BIRTH.lat, BIRTH.lon), frozenset)


def test_varga_d9_d10_inherit_range():
    # B-6 хвост (§4.5): варги D9/D10 мельче раши (3°20′/3°) — при широком допуске времени
    # Луна пересекает границу варги, и знак навамсы/дашамсы помечается range, даже если сам
    # раши стабилен. На точном времени ложного range нет.
    exact = calculate(BIRTH, as_of_date=AS_OF).vedic
    assert all(p.navamsa_stability == "stable" and p.dashamsa_stability == "stable"
               for p in exact.planets)
    fuzzy = BirthData(
        birth_date=date(1990, 3, 15), birth_time=time(14, 30), precision=P.APPROXIMATE,
        lat=55.7558, lon=37.6173, timezone="Europe/Moscow", sex="m", full_name=FN, name="Роман")
    chandra = next(p for p in calculate(fuzzy, as_of_date=AS_OF).vedic.planets
                   if p.name == "Чандра")
    assert chandra.navamsa_stability == "range"
    assert chandra.dashamsa_stability == "range"


def test_dm_strength_has_stability_no_false_range_on_exact():
    # B-6 хвост: свод силы ГД несёт устойчивость; на точном времени — без ложного range
    dm = calculate(BIRTH, as_of_date=AS_OF).chinese.dm_strength
    assert dm is not None and dm.stability == "stable"


def test_dm_class_signal_recomputable_at_instant():
    # сигнал устойчивости свода силы ГД — пересчитываемый дискретный класс на мгновение
    m = _moment(BIRTH)
    dt = m.hypotheses[0].utc_start
    cls = bz.day_master_class_at(dt, BIRTH.lon)
    assert cls in {"strong", "weak", "mixed"}


def test_dm_class_inherits_range_near_watch_boundary():
    # B-6 хвост (§4.5): рождение у границы стражи (14:50) при ±180 мин — столп часа смещается,
    # и свод силы ГД перестаёт быть определённым классом → stability range.
    b = BirthData(
        birth_date=date(1990, 3, 15), birth_time=time(14, 50), precision=P.APPROXIMATE,
        lat=55.7558, lon=37.6173, timezone="Europe/Moscow", sex="m", full_name=FN, name="Роман")
    dm = calculate(b, as_of_date=AS_OF).chinese.dm_strength
    assert dm is not None and dm.stability == "range"


def test_active_dasha_needs_as_of_date():
    # §1.4: без даты расчёта активная даша — явный not_computed:no_as_of_date (движок не читает
    # часы). Последовательность МД считается всегда — продукт не теряет её.
    c = calculate(BIRTH).vedic  # без as_of_date
    assert c.active_maha is None
    assert c.not_computed["dasha.vimshottari"] == "no_as_of_date"
    assert c.dasha_periods  # последовательность МД на месте


def test_calculate_is_deterministic_for_given_as_of_date():
    # §1.4 детерминизм: при фиксированной as_of_date повторный расчёт даёт ту же активную дашу,
    # независимо от стенных часов (раньше веда звала datetime.now).
    a = calculate(BIRTH, as_of_date=AS_OF).vedic
    b = calculate(BIRTH, as_of_date=AS_OF).vedic
    assert a.active_maha == b.active_maha is not None
    assert a.active_antara == b.active_antara


def test_no_sex_dayun_is_explicit_not_computed():
    # без пола да-юнь — явный not_computed:no_sex (пол обязателен, но контракт держит причину)
    b = BirthData(birth_date=date(1990, 3, 15), birth_time=time(14, 30), precision=P.EXACT,
                  lat=55.7558, lon=37.6173, timezone="Europe/Moscow", sex="", full_name=FN)
    c = calculate(b)
    assert c.chinese.not_computed["dayun"] == "no_sex"
    assert c.chinese.dayun is None


# ───────────────────────── golden на продуктовую проекцию ─────────────────────────


def test_product_carries_asc_mc():
    c = calculate(BIRTH).western
    assert c.asc is not None and c.asc.sign == "Лев"
    assert c.mc is not None and c.mc.sign  # MC посчитан


def test_product_carries_whole_sign_house():
    c = calculate(BIRTH).western
    sun = next(p for p in c.planets if p.name == "Солнце")
    assert sun.house_whole is not None
    assert sun.house is not None  # Плацидус тоже


def test_product_carries_navamsa_dashamsa():
    c = calculate(BIRTH).vedic
    surya = next(p for p in c.planets if p.name == "Сурья")
    assert surya.navamsa and surya.dashamsa


def test_product_carries_active_dasha():
    c = calculate(BIRTH, as_of_date=AS_OF).vedic
    assert c.active_maha is not None
    assert c.dasha_periods  # последовательность МД


def test_product_carries_dayun_and_name_contour():
    c = calculate(BIRTH)
    assert c.chinese.dayun is not None and len(c.chinese.dayun.decades) == 9
    nn = c.numerology.name_numbers
    assert all(nn[k].value is not None for k in ("expression", "heart", "persona", "maturity"))
