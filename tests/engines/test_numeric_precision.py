"""G17-S4-2g №6 (M5/M6): численные дефекты — полная точность на границах и направление аспекта.

M5 (округление до конца): термы/фасы (запад) и мулатрикона (веда) решаются по ГРАНИЦАМ
градусов. Если на вход идёт округлённый для показа градус, граница 5,99996° → round → 6,0000°
меняет терм/достоинство. Движок обязан считать по полной долготе, округляя лишь в отображении.

M6 (сходящийся/расходящийся): направление аспекта считалось finite-difference за 0,5 суток
(12 ч). Луна проходит ~6,5° за 12 ч и может перескочить точную точку — направление путалось.
Теперь шаг мгновенный (1 мин).
"""

from lunora.engines import western as we
from lunora.engines.vedic import dignity
from lunora.engines.western import PlanetView, WesternChart, _aspects, _dignity_row


def test_m5_western_term_uses_full_precision_not_rounded_degree():
    # Юпитер на 5,99996° Овна — в своём терме (Юпитер 0–6° Овна, +2). Округление для показа даёт
    # 6,0000° (round(5.99996,4)), что сместило бы терм на Венеру и обнулило балл.
    assert round(5.99996, 4) == 6.0  # демонстрация опасной границы
    jup = PlanetView(name="Юпитер", longitude=5.99996, speed=0.1, sign="Овен",
                     degree_in_sign=round(5.99996, 4), retrograde=False)
    ch = WesternChart(
        planets={"Юпитер": jup}, aspects=(), asc=0.0, mc=0.0, placidus=None,
        placidus_not_computed=None, has_time=True, sect="дневная", sect_stability="stable")
    r = _dignity_row("Юпитер", jup, ch)
    # полная точность → терм Юпитера учтён (+2), не перегрин
    assert r.detail["components"].get("term") == 2, r.detail["components"]
    assert r.value == 2
    assert r.detail["peregrine"] is False


def test_m5_vedic_moolatrikona_uses_full_precision():
    # Сурья на 19,99996° Симхи — ещё в мулатриконе (0–20°). Округление даёт 20,0000° → выпадение
    # в «своём знаке» (own). Полная точность сохраняет moolatrikona.
    assert dignity("Сурья", "Симха", 19.99996, {"Сурья": 4}) == "moolatrikona"
    assert dignity("Сурья", "Симха", round(19.99996, 4), {"Сурья": 4}) == "own"


def test_m6_applying_direction_not_overshot_by_step():
    # Луна (13°/сут) догоняет Солнце из-за спины: separation 2° и сокращается → сходящийся.
    # Прежний шаг 0,5 сут перебросил бы Луну на 6,5° за соединение → ложно «расходящийся».
    sun = PlanetView(name="Солнце", longitude=0.0, speed=1.0, sign="Овен",
                     degree_in_sign=0.0, retrograde=False)
    moon = PlanetView(name="Луна", longitude=358.0, speed=13.0, sign="Рыбы",
                      degree_in_sign=28.0, retrograde=False)
    conj = [a for a in _aspects({"Солнце": sun, "Луна": moon}) if a.type == "соединение"]
    assert conj and conj[0].applying is True


def test_m6_separating_direction_stable():
    # Луна впереди Солнца и уходит (separation растёт) → расходящийся, на малом шаге устойчиво.
    sun = PlanetView(name="Солнце", longitude=0.0, speed=1.0, sign="Овен",
                     degree_in_sign=0.0, retrograde=False)
    moon = PlanetView(name="Луна", longitude=2.0, speed=13.0, sign="Овен",
                      degree_in_sign=2.0, retrograde=False)
    conj = [a for a in _aspects({"Солнце": sun, "Луна": moon}) if a.type == "соединение"]
    assert conj and conj[0].applying is False
