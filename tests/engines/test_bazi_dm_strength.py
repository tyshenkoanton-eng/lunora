"""G17-S4-2f: сила господина дня Ба-Цзы (§5.11) — три признака + свод «ведущий сезон» 0.2.0.

Свод — авторское правило Луноры (`can_vote: false` до подписи практика): классификацию ведёт
сигнал сезона (得令), корни (通根) и опора (得势) — вторичные подтверждения.

    strong ⇔ сезон И (корни ИЛИ опора)
    weak   ⇔ ни один из трёх
    иначе  → mixed (школа молчит, «признаки расходятся»)

Значения свода по картам сверены с примерами §5.11 (A=strong, B=mixed, D=mixed). Прогон bazi.biz
(A–E=«слабый», F,G=«сильный») — отдельный эталон: он совпадает с нашим сводом на сильной ветви
(F,G=strong), но на картах A–E расходится — bazi.biz использует полную весовую модель, наш
season-led свод v1 намеренно грубее и на A–E молчит (mixed) либо зовёт strong (A). Расхождение
задокументировано в tests/golden/evidence/bazi-dm-strength.md, НЕ подгоняется (канон Lunera).
"""

from datetime import date, time

from lunora.engines import bazi as bz
from lunora.timeplace.resolve import resolve

# вход карт как в golden bazi-s2b.yaml (A–E) + сильные карты F,G (движок, Москва)
CARDS = {
    "A": (date(1984, 2, 4), time(15, 0), "Europe/Volgograd", 48.71378, 44.4976),
    "B": (date(1987, 6, 15), time(12, 0), "Europe/Moscow", 55.75204, 37.61781),
    "C": (date(1990, 12, 22), time(23, 40), "Europe/Moscow", 68.96778, 33.09922),
    "D": (date(1962, 8, 9), time(6, 15), "Europe/Moscow", 59.93863, 30.31413),
    "E": (date(1987, 6, 15), time(0, 50), "Europe/Moscow", 55.75204, 37.61781),
    "F": (date(1978, 6, 15), time(10, 0), "Europe/Moscow", 55.75204, 37.61781),
    "G": (date(1963, 3, 22), time(10, 0), "Europe/Moscow", 55.75204, 37.61781),
}
# свод §5.11 0.2.0 (наше авторское правило, сверено с примерами спецификации)
EXPECTED_CLASS = {
    "A": "strong", "B": "mixed", "C": "mixed", "D": "mixed", "E": "mixed",
    "F": "strong", "G": "strong",
}


def _chart(card: str):
    d, t, tz, lat, lon = CARDS[card]
    return bz.chart(resolve(d, t, tz, tolerance_minutes=0), lat, lon)


def _strength(card: str):
    return bz.day_master_strength(_chart(card))


def test_dm_class_matches_leading_season_rule_on_cards():
    for card, expected in EXPECTED_CLASS.items():
        got = _strength(card)["class"]
        assert got == expected, f"карта {card}: свод {got} ≠ ожидаемый {expected}"


def test_card_a_season_and_roots_give_strong():
    # A: ГД 戊 Земля, месяц 丑 (Земля) → сезон 旺; все корни «главные»; опора одна → strong
    s = _strength("A")
    assert s["day_master"] == "戊"
    assert s["season_support"] is True and s["season_state"] == "旺"
    assert all(lvl == "main" for _, lvl in s["roots"])
    assert s["roots_support"] is True
    assert s["support"] is False  # только 己 (один) → опоры нет
    assert s["class"] == "strong"


def test_card_b_season_absent_roots_present_is_mixed():
    # B: ГД 乙 Дерево, месяц 午 (Огонь) → сезон 休 (нет), но корень «главный» есть → mixed
    s = _strength("B")
    assert s["season_support"] is False and s["season_state"] == "休"
    assert s["roots_support"] is True
    assert s["support"] is False
    assert s["class"] == "mixed"


def test_card_f_all_three_support_is_strong():
    # F: ГД 戊, три столпа 戊 + сезон 午(Огонь)→相 → сезон да, опора да → strong
    s = _strength("F")
    assert s["season_support"] is True
    assert s["support"] is True
    assert s["class"] == "strong"


def test_signals_emit_dm_rows_with_detail():
    sig = [r for r in bz.signals(_chart("A")) if r.rule.id.startswith("bz.dm.")]
    by_id = {r.rule.id: r for r in sig}
    assert by_id["bz.dm.season"].value is True
    assert by_id["bz.dm.roots"].value is True
    assert by_id["bz.dm.class"].value == "strong"
    assert by_id["bz.dm.class"].stability == "convention"
    assert by_id["bz.dm.class"].detail["note"].startswith("can_vote:false")


def test_dm_strength_not_computed_without_birth_time():
    # без времени нет столпов дня/часа → сила ГД не считается
    ch = bz.chart(resolve(date(1987, 6, 15), None, "Europe/Moscow", tolerance_minutes=None),
                  55.75204, 37.61781)
    assert bz.day_master_strength(ch) is None
    miss = {r.rule.id: r for r in bz.signals(ch) if r.rule.id.startswith("bz.dm.")}
    assert set(miss) == {"bz.dm.season", "bz.dm.roots", "bz.dm.support", "bz.dm.class"}
    assert all(r.not_computed == "no_birth_time" for r in miss.values())


def test_product_exposes_dm_strength():
    from lunora.calc.engine import calculate
    from lunora.calc.types import BirthData
    from lunora.calc.types import BirthTimePrecision as P
    from lunora.engines.numerology import FullName

    bd = BirthData(
        birth_date=date(1984, 2, 4), birth_time=time(15, 0), precision=P.EXACT,
        lat=48.71378, lon=44.4976, timezone="Europe/Volgograd", sex="m",
        full_name=FullName("Тест", "Тест", "Тест"), name="Тест",
    )
    chinese = calculate(bd).chinese
    assert chinese.dm_strength is not None
    assert chinese.dm_strength.strength_class == "strong"
    assert chinese.dm_strength.season_state == "旺"
