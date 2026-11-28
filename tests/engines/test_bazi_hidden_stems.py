"""G17-S4-2b: скрытые стволы (§5.6) и баланс стихий (§5.7) движка Ба-Цзы.

Состав скрытых стволов — таблица §5.6 (Юань Хай Цзы Пин / Сань Мин Тун Хуэй). Веса —
авторское правило Луноры. Баланс стихий `count8`/`weighted` сверен с проработанным примером
§5.7 (карта A, **golden GB-14**): count8 1/0/5/0/2, weighted 1,7/0,3/3,8/0,1/2,1.
"""

from datetime import date, time

import pytest

from lunora.engines import bazi
from lunora.engines.bazi import BRANCHES, STEMS, hidden_stems
from lunora.timeplace import resolve

# карта A — Волгоград 04.02.1984 15:00 (GB-01/GB-14), пол m.
A_IN = dict(place_id="geonames:472757", lat=48.71378, lon=44.4976, zone="Europe/Volgograd")


def _chart_a(local_time=time(15, 0)):
    m = resolve(date(1984, 2, 4), local_time, A_IN["zone"], place_id=A_IN["place_id"])
    return bazi.chart(m, A_IN["lat"], A_IN["lon"], sex="m")


def _br(ch: str) -> int:
    return BRANCHES.index(ch)


# ── Состав скрытых стволов (§5.6) ────────────────────────────────────────────────

@pytest.mark.parametrize("branch,expected", [
    ("子", "癸"), ("丑", "己癸辛"), ("寅", "甲丙戊"), ("卯", "乙"),
    ("辰", "戊乙癸"), ("巳", "丙庚戊"), ("午", "丁己"), ("未", "己丁乙"),
    ("申", "庚壬戊"), ("酉", "辛"), ("戌", "戊辛丁"), ("亥", "壬甲"),
])
def test_hidden_stems_composition(branch, expected):
    got = "".join(STEMS[s] for s, _ in hidden_stems(_br(branch)))
    assert got == expected


@pytest.mark.parametrize("branch,weights", [
    ("子", (1.0,)), ("午", (0.7, 0.3)), ("丑", (0.6, 0.3, 0.1)),
])
def test_hidden_stem_weights(branch, weights):
    assert tuple(w for _, w in hidden_stems(_br(branch))) == weights


@pytest.mark.parametrize("branch", list(BRANCHES))
def test_hidden_stem_weights_sum_to_one(branch):
    assert round(sum(w for _, w in hidden_stems(_br(branch))), 6) == 1.0


# ── Баланс стихий (§5.7), golden GB-14 карта A ───────────────────────────────────

def test_element_balance_card_a_matches_gb14():
    count8, weighted, hidden_only = bazi.element_balance(_chart_a())
    assert count8 == {"Дерево": 1, "Огонь": 0, "Земля": 5, "Металл": 0, "Вода": 2}
    assert weighted == {"Дерево": 1.7, "Огонь": 0.3, "Земля": 3.8, "Металл": 0.1, "Вода": 2.1}
    assert round(sum(weighted.values()), 4) == 8.0
    # стихии, которых нет в count8, но есть в скрытых стволах (§5.7): Металл (0,1), Огонь (0,3)
    assert set(hidden_only) == {"Металл", "Огонь"}


def test_element_balance_none_without_time():
    assert bazi.element_balance(_chart_a(local_time=None)) is None


# ── Сигналы ──────────────────────────────────────────────────────────────────────

def test_hidden_stems_signal_per_pillar():
    rows = {r.detail["pillar"]: r for r in bazi.signals(_chart_a())
            if r.rule.id == "bz.hidden_stems"}
    assert rows["month"].value == "己癸辛" and rows["month"].detail["branch"] == "丑"
    stems = rows["month"].detail["stems"]
    assert [s["stem"] for s in stems] == ["己", "癸", "辛"]
    assert [s["weight"] for s in stems] == [0.6, 0.3, 0.1]
    assert stems[0]["element"] == "Земля"  # 己 — Земля


def test_balance_signals_present_with_time():
    ids = {r.rule.id for r in bazi.signals(_chart_a()) if r.is_computed}
    assert {"bz.elements.count8", "bz.elements.weighted", "bz.elements.hidden_only"} <= ids


def test_balance_and_day_hour_hidden_not_computed_without_time():
    rows = bazi.signals(_chart_a(local_time=None))
    missing = {(r.rule.id, r.detail.get("pillar")): r for r in rows if not r.is_computed}
    # день/час — скрытые стволы недоступны
    assert missing[("bz.hidden_stems", "day")].not_computed == "no_birth_time"
    assert missing[("bz.hidden_stems", "hour")].not_computed == "no_birth_time"
    # год/месяц — скрытые стволы есть
    present = {r.detail.get("pillar") for r in rows
               if r.rule.id == "bz.hidden_stems" and r.is_computed}
    assert {"year", "month"} <= present
    # баланс стихий целиком not_computed
    bal_missing = {r.rule.id for r in rows
                   if r.rule.id.startswith("bz.elements.") and not r.is_computed}
    assert bal_missing == {"bz.elements.count8", "bz.elements.weighted", "bz.elements.hidden_only"}
