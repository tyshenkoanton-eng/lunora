"""Сквозной сторож гигиены голоса (внешнее ревью движка, 2026-12-04, B-2/вердикт №7).

Принцип §0.2/П-2 + §8.2: авторское правило (порог, вес, свод, бинаризация, которых нет в
первоисточнике) не может попасть в консенсус как каноническое. Формально: **ни один сигнал с
`method_status != "canonical"` не имеет права голоса** (`can_vote=True`).

`Result.__post_init__` уже запрещает голос `experimental`. Этот сторож расширяет правило на
`authorial` и проверяет его на РЕАЛЬНОЙ эмиссии всех четырёх движков, а не только на уровне типа —
чтобы новый авторский сигнал, созданный через `Result.computed(...)` без `method_status`
(= `canonical` по умолчанию), не проскочил «голосующим». Ровно этот дефект нашло внешнее ревью:
`bz.dm.season/roots/support` и баланс стихий эмитились каноническими и голосовали.
"""

from datetime import date, time

from lunora.engines import bazi as bz
from lunora.engines import numerology as num
from lunora.engines import vedic as vd
from lunora.engines import western as we
from lunora.engines.numerology import FullName
from lunora.timeplace.resolve import resolve

LAT, LON, TZ = 48.71378, 44.4976, "Europe/Volgograd"
BD, BT = date(1984, 2, 4), time(15, 0)
AS_OF = date(2026, 1, 1)
FN = FullName("Тест", "Тестов", "Тестович")

# Авторские сигналы Ба-Цзы, которые обязаны быть помечены authorial и НЕ голосовать:
# §5.11 (бинаризации трёх признаков силы) + §5.6/§5.7 (веса и состав «8» — авторские).
BAZI_AUTHORIAL = {
    "bz.dm.season", "bz.dm.roots", "bz.dm.support",
    "bz.elements.count8", "bz.elements.weighted", "bz.elements.hidden_only",
}


def _all_signals():
    moment = resolve(BD, BT, TZ, tolerance_minutes=0)
    rows = []
    rows += we.signals(we.chart(moment, LAT, LON))
    rows += vd.signals(vd.chart(moment, LAT, LON, now=AS_OF))
    rows += bz.signals(bz.chart(moment, LAT, LON, sex="m"))
    res = num.calculate(birth_date=BD, name_birth=FN)
    rows += num.signals(res)
    return rows


def test_no_non_canonical_signal_can_vote():
    """Главный инвариант: authorial/experimental-сигнал не голосует (на живой эмиссии)."""
    offenders = [
        (r.rule.id, r.method_status)
        for r in _all_signals()
        if r.method_status != "canonical" and r.can_vote
    ]
    assert not offenders, f"неканонические сигналы с правом голоса: {offenders}"


def test_bazi_authorial_signals_marked_and_silenced():
    """Авторские своды/веса Ба-Цзы: method_status=authorial и can_vote=False."""
    by_id = {r.rule.id: r for r in bz.signals(bz.chart(resolve(BD, BT, TZ, tolerance_minutes=0),
                                                       LAT, LON, sex="m"))}
    for rid in BAZI_AUTHORIAL:
        assert rid in by_id, f"сигнал {rid} не эмитирован"
        r = by_id[rid]
        assert r.method_status == "authorial", (
            f"{rid}: method_status={r.method_status} ≠ authorial")
        assert r.can_vote is False, f"{rid}: can_vote={r.can_vote} ≠ False"


def test_dm_class_stays_experimental_non_voting():
    """Итоговый свод силы ГД — по-прежнему experimental и не голосует (не регрессировать)."""
    by_id = {r.rule.id: r for r in bz.signals(bz.chart(resolve(BD, BT, TZ, tolerance_minutes=0),
                                                       LAT, LON, sex="m"))}
    assert by_id["bz.dm.class"].method_status == "experimental"
    assert by_id["bz.dm.class"].can_vote is False
