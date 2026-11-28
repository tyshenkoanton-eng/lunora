"""G17-S4-2 (веда): достоинства граха (§4.5, `v.dignity`).

Класс по первому совпавшему: exalted → moolatrikona → own → debilitated → иначе пятеричная
дружба (свод природной и временной) к управителю знака. Таблицы — БПХС (§4.5). Узлы —
`rule_not_formalized`. Числа сверены построчно с таблицей спеки.
"""

from datetime import date, time

import pytest

from lunora.engines import vedic
from lunora.engines.vedic import RASHIS, dignity
from lunora.timeplace import resolve


def _pos(**overrides):
    p = {g: 0 for g in ("Сурья", "Чандра", "Мангала", "Будха", "Гуру", "Шукра", "Шани")}
    p.update({k: RASHIS.index(v) if isinstance(v, str) else v for k, v in overrides.items()})
    return p


# ── Пять классов достоинства (§4.5 таблица) ──────────────────────────────────────

@pytest.mark.parametrize("graha,sign", [
    ("Сурья", "Меша"), ("Чандра", "Вришабха"), ("Мангала", "Макара"), ("Будха", "Канья"),
    ("Гуру", "Карка"), ("Шукра", "Мина"), ("Шани", "Тула"),
])
def test_exaltation_whole_sign(graha, sign):
    assert dignity(graha, sign, 29.0, _pos()) == "exalted"


@pytest.mark.parametrize("graha,sign", [
    ("Сурья", "Тула"), ("Чандра", "Вришчика"), ("Мангала", "Карка"), ("Будха", "Мина"),
    ("Гуру", "Макара"), ("Шукра", "Канья"), ("Шани", "Меша"),
])
def test_debilitation_whole_sign(graha, sign):
    assert dignity(graha, sign, 1.0, _pos()) == "debilitated"


@pytest.mark.parametrize("graha,sign,deg", [
    # Будха и Чандра исключены: их знак мулатрикона совпадает со знаком экзальтации,
    # на весь знак берётся exalted (test_exaltation_beats_moolatrikona_*).
    ("Сурья", "Симха", 10.0), ("Мангала", "Меша", 5.0),
    ("Гуру", "Дхану", 5.0), ("Шукра", "Тула", 10.0), ("Шани", "Кумбха", 10.0),
])
def test_moolatrikona_in_range(graha, sign, deg):
    assert dignity(graha, sign, deg, _pos()) == "moolatrikona"


def test_exaltation_beats_moolatrikona_for_mercury():
    # Будха: экзальтация (Канья 15°) и мулатрикона (Канья 15–20°) в одном знаке → exalted.
    assert dignity("Будха", "Канья", 17.0, _pos()) == "exalted"


def test_moolatrikona_boundary_gives_own_above_range():
    # Сурья в Симхе: 0–20° — мулатрикона, 20–30° — своя раши (Симха — знак Сурьи).
    assert dignity("Сурья", "Симха", 19.99, _pos()) == "moolatrikona"
    assert dignity("Сурья", "Симха", 20.0, _pos()) == "own"


def test_exaltation_beats_moolatrikona_for_moon():
    # Чандра: экзальтация и мулатрикона в одном знаке (Вришабха) — на весь знак берётся exalted.
    assert dignity("Чандра", "Вришабха", 15.0, _pos()) == "exalted"


@pytest.mark.parametrize("graha,sign", [
    ("Мангала", "Вришчика"), ("Будха", "Митхуна"), ("Гуру", "Мина"),
    ("Шукра", "Вришабха"), ("Шани", "Макара"),
])
def test_own_sign(graha, sign):
    assert dignity(graha, sign, 25.0, _pos()) == "own"


def test_nodes_not_formalized():
    assert dignity("Раху", "Меша", 5.0, _pos()) is None
    assert dignity("Кету", "Тула", 5.0, _pos()) is None


# ── Пятеричная дружба (свод природной × временной) ───────────────────────────────

def test_composite_great_friend():
    # Сурья в Дхану (упр. Гуру — природный друг); Гуру во 2-м знаке от Сурьи → врем. друг.
    assert dignity("Сурья", "Дхану", 5.0, _pos(Сурья="Дхану", Гуру="Макара")) == "great_friend"


def test_composite_friend_from_neutral_plus_temporal_friend():
    # Сурья в Митхуне (упр. Будха — природно нейтрален); Будха во 2-м знаке → врем. друг.
    assert dignity("Сурья", "Митхуна", 5.0, _pos(Сурья="Митхуна", Будха="Карка")) == "friend"


def test_composite_neutral_from_friend_plus_temporal_enemy():
    # природный друг (Гуру) + временной враг (Гуру в 5-м знаке от Сурьи) → нейтрал.
    assert dignity("Сурья", "Дхану", 5.0, _pos(Сурья="Дхану", Гуру="Меша")) == "neutral"


def test_composite_great_enemy():
    # Сурья в Вришабхе (упр. Шукра — природный враг); Шукра в 1-м знаке → врем. враг.
    assert dignity("Сурья", "Вришабха", 5.0, _pos(Сурья="Вришабха", Шукра="Вришабха")) \
        == "great_enemy"


# ── Сигнал на реальной карте ─────────────────────────────────────────────────────

def test_dignity_signal_card_a():
    m = resolve(date(1984, 2, 4), time(15, 0), "Europe/Volgograd", place_id="geonames:472757")
    ch = vedic.chart(m, 48.71378, 44.4976)
    rows = {r.detail["body"]: r for r in vedic.signals(ch) if r.rule.id == "v.dignity"}
    assert rows["Шани"].value == "exalted"       # Шани в Туле
    assert rows["Гуру"].value == "moolatrikona"  # Гуру в Дхану 0–10°
    assert not rows["Раху"].is_computed and rows["Раху"].not_computed == "rule_not_formalized"
    # каждый классический грах получил класс
    classical = {"Сурья", "Чандра", "Мангала", "Будха", "Гуру", "Шукра", "Шани"}
    assert all(rows[g].is_computed for g in classical)
