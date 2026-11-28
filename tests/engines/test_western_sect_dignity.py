"""G17-S4-2a шаг 2: секта (§3.2) и эссенциальный балл как сигналы западного движка.

Проводка `western_dignity.essential_own` в `western.signals()`: сигнал `w.sect`
(дневная/ночная, `range` у горизонта — GW-06) и `w.dignity.essential_own` на каждую
из семи классических планет. Без времени секта `no_birth_time`, а балл, зависящий от
секты через триплицитет, становится `range` (§134).
"""

from datetime import date, time

from lunora.engines import western
from lunora.engines.western_dignity import CLASSICAL, SIGNS
from lunora.timeplace import resolve

# карта A — Волгоград 04.02.1984 15:00 (та же, что в test_western_rules); §3.2 пример A → дневная.
A_IN = dict(place_id="geonames:472757", lat=48.71378, lon=44.4976, zone="Europe/Volgograd")


def _chart(local_time, *, tolerance_minutes=0):
    m = resolve(date(1984, 2, 4), local_time, A_IN["zone"],
                place_id=A_IN["place_id"], tolerance_minutes=tolerance_minutes)
    return western.chart(m, A_IN["lat"], A_IN["lon"])


def _by_id(rows, rule_id):
    return [r for r in rows if r.rule.id == rule_id]


# ── Порядок знаков совпадает с western (сторож на дубликат после разрыва цикла) ──────

def test_signs_match_western():
    assert SIGNS == western.SIGNS


# ── Секта (§3.2) ─────────────────────────────────────────────────────────────────

def test_sect_card_a_is_day():
    ch = _chart(time(15, 0))
    assert ch.sect == "дневная" and ch.sect_stability == "stable"
    sect = _by_id(western.signals(ch), "w.sect")
    assert len(sect) == 1 and sect[0].value == "дневная" and sect[0].stability == "stable"


def test_sect_no_time_is_not_computed():
    ch = _chart(None)
    assert ch.sect is None
    sect = _by_id(western.signals(ch), "w.sect")
    assert len(sect) == 1 and not sect[0].is_computed
    assert sect[0].not_computed == "no_birth_time"


def test_sect_range_when_horizon_crossed_within_tolerance():
    # ±4 ч около 15:00 → край окна 19:00 (после заката) → секта пересекает горизонт (GW-06).
    ch = _chart(time(15, 0), tolerance_minutes=240)
    assert ch.sect == "дневная" and ch.sect_stability == "range"
    sect = _by_id(western.signals(ch), "w.sect")[0]
    assert sect.value == "дневная" and sect.stability == "range"


# ── Эссенциальный балл как сигнал ────────────────────────────────────────────────

def test_dignity_rows_only_for_seven_classical():
    bodies = {r.detail["body"]
              for r in _by_id(western.signals(_chart(time(15, 0))), "w.dignity.essential_own")}
    assert bodies == set(CLASSICAL)
    assert "Раху" not in bodies and "Уран" not in bodies


def test_dignity_values_match_chart_a():
    vals = {r.detail["body"]: r.value
            for r in _by_id(western.signals(_chart(time(15, 0))), "w.dignity.essential_own")}
    # Марс в Скорпионе: обитель+5, триплицитет воды+3 = 8; Солнце в Водолее: изгнание −5.
    assert vals["Марс"] == 8
    assert vals["Солнце"] == -5
    assert vals["Венера"] == 3  # триплицитет земли днём


def test_dignity_range_without_time_when_triplicity_sect_dependent():
    rows = {r.detail["body"]: r
            for r in _by_id(western.signals(_chart(None)), "w.dignity.essential_own")}
    venus = rows["Венера"]  # Венера в Козероге: днём триплицитет земли +3, ночью — перегрин −5
    assert venus.stability == "range"
    assert venus.value == [-5, 3]
    assert venus.detail["day_value"] == 3 and venus.detail["night_value"] == -5


def test_dignity_stable_without_time_when_sect_irrelevant():
    # Марс в Скорпионе: триплицитет воды — Марс днём и ночью, обитель от секты не зависит → stable.
    mars = {r.detail["body"]: r
            for r in _by_id(western.signals(_chart(None)), "w.dignity.essential_own")}["Марс"]
    assert mars.stability == "stable" and mars.value == 8
