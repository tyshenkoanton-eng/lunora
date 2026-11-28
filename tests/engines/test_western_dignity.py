"""G17-S4-2a: эссенциальные достоинства по Лилли (ENGINE-SPEC §3.1–3.4).

Golden — из проработанных примеров спеки (§3.4, карты A/B/C/D). Числа —
классические таблицы Лилли (CA с. 104/115), статус спеки `draft` (страницы
Антон сверяет со сканом); правила сложения и перегрина — §8.4 Р-4.
"""

import pytest

from lunora.engines.western_dignity import essential_own, face_ruler

# ── Фасы (халдейский порядок), самопроверка §3.3 ────────────────────────────

@pytest.mark.parametrize("sign,deg,expected", [
    ("Овен", 0.0, "Марс"),
    ("Овен", 10.0, "Солнце"),
    ("Рыбы", 20.0, "Марс"),   # индекс 35 → 35 mod 7 = 0 → Марс
])
def test_face_ruler_selfcheck(sign, deg, expected):
    assert face_ruler(sign, deg) == expected


# ── Эссенциальный балл: карта A (дневная) ───────────────────────────────────

@pytest.mark.parametrize("planet,sign,deg,value,peregrine", [
    ("Марс", "Скорпион", 11.80, 8, False),     # обитель+5, триплицитет воды+3
    ("Венера", "Козерог", 11.85, 3, False),    # триплицитет земли днём+3
    ("Юпитер", "Козерог", 3.25, -3, False),    # падение−4, фас I +1
    ("Сатурн", "Скорпион", 16.03, -5, True),   # перегрин (нет достоинств)
    ("Солнце", "Водолей", 14.82, -5, True),    # изгнание−5 + перегрин (не удваивается)
    ("Луна", "Рыбы", 11.68, -5, True),         # перегрин
    ("Меркурий", "Козерог", 23.38, -5, True),  # перегрин
])
def test_essential_card_a_day(planet, sign, deg, value, peregrine):
    r = essential_own(planet, sign, deg, is_day=True)
    assert r.value == value, r.components
    assert r.peregrine is peregrine


# ── Карты C (ночная), D, B ──────────────────────────────────────────────────

def test_essential_card_c_night_jupiter():
    r = essential_own("Юпитер", "Лев", 12.75, is_day=False)
    assert r.value == 4 and not r.peregrine   # триплицитет огня ночью+3, фас II +1


def test_essential_card_c_night_saturn():
    r = essential_own("Сатурн", "Козерог", 24.62, is_day=False)
    assert r.value == 5 and not r.peregrine   # обитель


def test_essential_card_d_jupiter():
    r = essential_own("Юпитер", "Рыбы", 10.5, is_day=True)
    assert r.value == 8   # обитель+5, терм 8–14 Юпитер+2, фас II +1 (секта не влияет)


def test_essential_card_d_moon_fall_peregrine():
    r = essential_own("Луна", "Скорпион", 21.4, is_day=True)
    assert r.value == -4 and r.peregrine   # падение−4; перегрин отдельно, не суммируется


def test_essential_card_b_mars():
    # Марс в Раке: триплицитет воды (секта не влияет) +3, падение−4 = −1, не перегрин
    assert essential_own("Марс", "Рак", 16.3, is_day=True).value == -1
    assert essential_own("Марс", "Рак", 16.3, is_day=False).value == -1


# ── Поведение контракта ─────────────────────────────────────────────────────

def test_outer_planet_has_no_dignity():
    assert essential_own("Плутон", "Скорпион", 5.0, is_day=True) is None
    assert essential_own("Раху", "Овен", 5.0, is_day=True) is None


def test_components_expose_applied_dignities():
    r = essential_own("Марс", "Скорпион", 11.80, is_day=True)
    assert r.components["domicile"] == 5
    assert r.components["triplicity"] == 3
    assert "term" not in r.components   # терм Скорпиона 6–14 — Юпитер, не Марс
