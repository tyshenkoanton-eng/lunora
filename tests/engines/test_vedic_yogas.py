"""G17-S4-2e: детектор ведических йог I (§4.6) против эталона Jagannatha Hora (карты A–E).

Scope PR-1 — позиционные семьи: Панча-Махапуруша (граха в кендре в своём/экзальтации/мулатрикона
знаке) и Будха-Адитья (Солнце+Меркурий в одном знаке; JH зовёт её Nipuna). Сверено с панелью
Yogas в JH 8.0 (расшифровки /mnt/project-files/s4-plan/jh-yogas/{A..E}.md, настройки S2d):
A=Hamsa; B=Malavya+Будха-Адитья; C=Будха-Адитья; D,E — ни одной из этих двух семей.
Светильные/набхаса/Раджа-йоги — следующими PR.
"""

from datetime import date, time

from lunora.engines import vedic as vd
from lunora.timeplace.resolve import resolve

# вход карт A–E — как в golden bazi-s2b.yaml (место/дата/время/координаты)
CARDS = {
    "A": (date(1984, 2, 4), time(15, 0), "Europe/Volgograd", 48.71378, 44.4976),
    "B": (date(1987, 6, 15), time(12, 0), "Europe/Moscow", 55.75204, 37.61781),
    "C": (date(1990, 12, 22), time(23, 40), "Europe/Moscow", 68.96778, 33.09922),
    "D": (date(1962, 8, 9), time(6, 15), "Europe/Moscow", 59.93863, 30.31413),
    "E": (date(1987, 6, 15), time(0, 50), "Europe/Moscow", 55.75204, 37.61781),
}
# эталон JH (только семьи из scope PR-1)
EXPECTED = {
    "A": {"Hamsa"},
    "B": {"Malavya", "Budha-Aditya"},
    "C": {"Budha-Aditya"},
    "D": set(),
    "E": set(),
}


def _chart(card: str):
    d, t, tz, lat, lon = CARDS[card]
    return vd.chart(resolve(d, t, tz, tolerance_minutes=0), lat, lon)


def test_yogas_match_jagannatha_hora_on_cards():
    for card, expected in EXPECTED.items():
        names = {y.name for y in vd.yogas(_chart(card))}
        assert names == expected, f"карта {card}: {names} ≠ эталон JH {expected}"


def test_hamsa_is_jupiter_in_kendra_with_strong_dignity():
    # A: Гуру в Дхану (своя раша) в 7-й бхаве (кендра) → Hamsa
    hits = {y.name: y for y in vd.yogas(_chart("A"))}
    assert "Hamsa" in hits
    h = hits["Hamsa"]
    assert h.family == "pancha_mahapurusha"
    assert h.givers == ("Гуру",)


def test_budha_aditya_sun_and_mercury_same_sign():
    # B: Сурья и Будха в Митхуне → Будха-Адитья (JH: Nipuna)
    hits = {y.name: y for y in vd.yogas(_chart("B"))}
    assert "Budha-Aditya" in hits
    y = hits["Budha-Aditya"]
    assert y.family == "sun_mercury"
    assert set(y.givers) == {"Сурья", "Будха"}


def test_no_pancha_mahapurusha_when_strong_graha_outside_kendra():
    # C: Гуру экзальтирован (Карка), но в 12-й бхаве — не кендра → Hamsa НЕ срабатывает
    names = {y.name for y in vd.yogas(_chart("C"))}
    assert "Hamsa" not in names


def test_signals_emit_yoga_rows_with_detail():
    rows = [r for r in vd.signals(_chart("B")) if r.rule.id == "v.yoga"]
    vals = {r.value for r in rows if r.is_computed}
    assert {"Malavya", "Budha-Aditya"} <= vals
    mal = next(r for r in rows if r.value == "Malavya")
    assert mal.detail["family"] == "pancha_mahapurusha"
    assert mal.detail["givers"] == ["Шукра"]


def test_yoga_not_computed_without_birth_time():
    # без времени нет лагны → кендры неизвестны → явный not_computed:no_birth_time
    ch = vd.chart(resolve(date(1987, 6, 15), None, "Europe/Moscow", tolerance_minutes=None),
                  55.75204, 37.61781)
    assert vd.yogas(ch) == []
    miss = [r for r in vd.signals(ch) if r.rule.id == "v.yoga"]
    assert len(miss) == 1 and miss[0].not_computed == "no_birth_time"
