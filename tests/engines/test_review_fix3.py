"""Фикс M-1 по внешнему ревью движка (2026-12-04): устойчивость секты — общим механизмом.

Раньше `w.sect` считал устойчивость по двум краям ОСНОВНОЙ гипотезы (`western.py`), в обход
общего `_stab` (все гипотезы смещения + бисекция по интервалу). Секта — база триплицитета, а
через неё — эссенциальный балл, поэтому её устойчивость должна считаться так же, как у ASC,
куспидов и аспектов. Теперь продукт считает `sect_stability` через `_stab(…, western.sect_at)`.
"""

from datetime import UTC, date, datetime, time, timedelta

from lunora.calc.engine import calculate
from lunora.calc.stability import values_on
from lunora.calc.types import BirthData
from lunora.calc.types import BirthTimePrecision as P
from lunora.engines import western as we
from lunora.engines.numerology import FullName
from lunora.timeplace.resolve import resolve

_FN = FullName("Тест", "Тестов", "Тестович")
LAT, LON, TZ = 55.75204, 37.61781, "Europe/Moscow"


def _bd(birth_time, precision):
    return BirthData(
        birth_date=date(1984, 2, 4), birth_time=birth_time, precision=precision,
        lat=LAT, lon=LON, timezone=TZ, sex="m", full_name=_FN, name="Тест",
    )


def test_sect_at_matches_engine_value():
    moment = resolve(date(1984, 2, 4), time(15, 0), TZ, tolerance_minutes=0)
    ch = we.chart(moment, LAT, LON)
    t0 = moment.hypotheses[0].utc_start
    assert we.sect_at(t0, LAT, LON) == ch.sect


def test_exact_time_sect_is_stable():
    western = calculate(_bd(time(15, 0), P.EXACT)).western
    assert western.sect == "дневная" or western.sect == "ночная"
    assert western.sect_stability == "stable"


def test_stab_mechanism_detects_sect_crossing():
    """Окно допуска времени, накрывающее пересечение горизонта, видит обе секты (range)."""
    base = datetime(1984, 2, 4, tzinfo=UTC)
    def sig(dt):
        return we.sect_at(dt, LAT, LON)
    # находим смену секты за сутки (она всегда есть — восход/заход)
    prev, flip = sig(base), None
    for k in range(1, 24 * 6 + 1):
        t = base + timedelta(minutes=10 * k)
        if sig(t) != prev:
            flip = t
            break
        prev = sig(t)
    assert flip is not None, "за сутки секта обязана смениться"
    vals = values_on(sig, flip - timedelta(minutes=60), flip + timedelta(minutes=60))
    assert len(vals) == 2, "окно вокруг пересечения горизонта должно видеть обе секты"
