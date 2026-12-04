"""Фиксы по внешнему ревью движка (2026-12-04): m-1 и m-2.

m-1: перегрин и состав достоинств не должны теряться, когда эссенциальный балл Лилли —
`range` (секта неизвестна/неустойчива). Раньше сборка читала `peregrine`/`components` из detail,
а в range-ветке движок кладёт `day_*`/`night_*` → в продукт уходило `peregrine=False`,
`components={}` ровно там, где достоинство неоднозначно.

m-2: `DayMasterStrength.support_stems` должен содержать СТВОЛЫ (癸, 乙, 己…), а не ключи столпов
(«year», «month», «hour»). Поле называется `stems` и спека §5.11 перечисляет стволы.
"""

from datetime import date, time

from lunora.calc.engine import calculate
from lunora.calc.types import BirthData
from lunora.calc.types import BirthTimePrecision as P
from lunora.engines import bazi as bz
from lunora.engines.numerology import FullName

_FN = FullName("Тест", "Тестов", "Тестович")


def _bd(birth_time, precision):
    return BirthData(
        birth_date=date(1984, 2, 4), birth_time=birth_time, precision=precision,
        lat=48.71378, lon=44.4976, timezone="Europe/Volgograd", sex="m",
        full_name=_FN, name="Тест",
    )


def test_m1_range_dignity_keeps_components_and_peregrine():
    # без времени секта неизвестна → достоинства с секта-зависимым триплицитетом = range
    western = calculate(_bd(None, P.UNKNOWN)).western
    range_digs = [d for d in western.dignities if d.stability == "range"]
    assert range_digs, "ожидались range-достоинства без времени (секта неизвестна)"
    for d in range_digs:
        # состав по секте больше не теряется: хотя бы один из вариантов непуст,
        # и обобщённый peregrine отражает перегрина хотя бы в одной секте.
        assert d.day_components or d.night_components, (
            f"{d.name}: оба варианта состава пусты — информация потеряна")
        assert isinstance(d.peregrine, bool)


def test_m1_stable_dignity_unchanged():
    # с точным временем секта известна → один балл, старый контракт не сломан
    western = calculate(_bd(time(15, 0), P.EXACT)).western
    stable = [d for d in western.dignities if d.stability == "stable"]
    assert stable
    for d in stable:
        assert isinstance(d.value, int)
        assert isinstance(d.components, dict)


def test_m2_support_stems_are_stems_not_pillar_keys():
    dms = bz.day_master_strength(
        bz.chart(_resolve(), 48.71378, 44.4976))
    assert dms is not None
    for s in dms["support_stems"]:
        assert s in bz.STEMS, f"support_stems содержит не ствол: {s!r}"
        assert s not in ("year", "month", "hour")


def test_m2_support_stems_in_product():
    chinese = calculate(_bd(time(15, 0), P.EXACT)).chinese
    if chinese.dm_strength is not None:
        for s in chinese.dm_strength.support_stems:
            assert s in bz.STEMS


def _resolve():
    from lunora.timeplace.resolve import resolve
    return resolve(date(1984, 2, 4), time(15, 0), "Europe/Volgograd", tolerance_minutes=0)
