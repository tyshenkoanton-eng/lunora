"""G17-S4-2b (продолжение): десять богов (十神, §5.8) движка Ба-Цзы.

Бог ствола относительно господина дня: r по стихии (цикл порождения), p по полярности.
Считается для трёх проявленных стволов (кроме господина дня) и каждого скрытого ствола всех
четырёх ветвей; командование месяца — бог главного скрытого ствола ветви месяца.
Golden §5.8 (карта A, господин 戊): 癸→正财, 乙→正官, 己→劫财.
"""

from datetime import date, time

import pytest

from lunora.engines import bazi
from lunora.engines.bazi import STEMS, TEN_GODS, ten_god
from lunora.timeplace import resolve

A_IN = dict(place_id="geonames:472757", lat=48.71378, lon=44.4976, zone="Europe/Volgograd")


def _chart_a(local_time=time(15, 0)):
    m = resolve(date(1984, 2, 4), local_time, A_IN["zone"], place_id=A_IN["place_id"])
    return bazi.chart(m, A_IN["lat"], A_IN["lon"], sex="m")


def _si(ch: str) -> int:
    return STEMS.index(ch)


# ── Формула (§5.8), golden-примеры спеки ─────────────────────────────────────────

@pytest.mark.parametrize("stem,expected", [
    ("癸", "正财"),   # r=2, другая полярность (пример спеки)
    ("乙", "正官"),   # r=3, другая полярность
    ("己", "劫财"),   # r=0, другая полярность
    ("戊", "比肩"),   # сам господин: та же стихия, та же полярность
    ("壬", "偏财"),   # r=2, та же полярность
    ("庚", "食神"),   # r=1, та же полярность (господин порождает)
])
def test_ten_god_vs_day_master_wu(stem, expected):
    assert ten_god(_si(stem), _si("戊")) == expected


def test_ten_gods_table_is_complete():
    assert len(TEN_GODS) == 10
    assert set(TEN_GODS.values()) == {
        "比肩", "劫财", "食神", "伤官", "偏财", "正财", "七杀", "正官", "偏印", "正印",
    }


# ── Сигналы на карте A ───────────────────────────────────────────────────────────

def _ten(ch):
    return {r.detail["position"]: r.value
            for r in bazi.signals(ch) if r.rule.id == "bz.ten_gods"}


def test_manifest_ten_gods_card_a():
    t = _ten(_chart_a())
    assert t["year.stem"] == "正财"
    assert t["month.stem"] == "正官"
    assert t["hour.stem"] == "劫财"


def test_day_master_excluded_from_manifest():
    # господин дня — опора, его собственный проявленный ствол бога не получает
    assert "day.stem" not in _ten(_chart_a())


def test_hidden_ten_gods_present_card_a():
    t = _ten(_chart_a())
    assert t["day.hidden.0"] == "比肩"   # 戊 — сам господин в скрытых
    assert t["year.hidden.0"] == "偏财"  # 壬, та же полярность


def test_month_command_card_a():
    rows = [r for r in bazi.signals(_chart_a()) if r.rule.id == "bz.month_command"]
    assert len(rows) == 1
    assert rows[0].value == "劫财" and rows[0].detail["stem"] == "己"  # главный скрытый 丑


def test_ten_gods_not_computed_without_time():
    rows = bazi.signals(_chart_a(local_time=None))
    miss = {r.rule.id: r for r in rows if not r.is_computed}
    assert miss["bz.ten_gods"].not_computed == "no_birth_time"
    assert miss["bz.month_command"].not_computed == "no_birth_time"
    assert not any(r.rule.id == "bz.ten_gods" and r.is_computed for r in rows)
