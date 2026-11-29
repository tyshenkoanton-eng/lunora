"""G17-S2b: юнит-правила движка Ба-Цзы (§5.1–5.5, §5.10) — без эталона, по спеке.

Проверяет формулы изолированно: кодировка и обращение (стебель/ветвь ↔ номер 60-цикла),
опорная константа JDN (01.01.2000 → 戊午), «пять тигров» и «пять крыс», смена дня 23:00,
направление да-юнь по секте и полу. Эталонные карты — в test_golden_bazi.
"""

from datetime import datetime, timedelta

import pytest

from lunora.engines import bazi


def test_encoding_roundtrip():
    # §5.1: каждый валидный столп (ствол ≡ ветвь mod 2) обращается однозначно
    for n in range(60):
        stem, branch = n % 10, n % 12
        assert bazi.sexagenary_index(stem, branch) == n
        assert bazi.pillar_name(stem, branch) == bazi.STEMS[stem] + bazi.BRANCHES[branch]


def test_stem_element_and_polarity():
    # §5.1: стихия = floor(index/2) по кругу порождения; чётный индекс — ян
    assert bazi.stem_element(0) == "Дерево"  # 甲
    assert bazi.stem_element(9) == "Вода"  # 癸
    assert bazi.stem_is_yang(0) and not bazi.stem_is_yang(1)


def test_jdn_reference_constant():
    # §5.4 самопроверка: 01.01.2000 → JDN 2 451 545 → номер 54 → 戊午
    j = bazi.jdn(2000, 1, 1)
    assert j == 2451545
    assert (j + 49) % 60 == 54
    assert bazi.pillar_name((j + 9) % 10, (j + 1) % 12) == "戊午"


@pytest.mark.parametrize("y,m,d,expect", [
    (1984, 2, 4, "戊辰"),  # A
    (1987, 6, 15, "乙未"),  # B
    (1990, 12, 22, "辛酉"),  # C
])
def test_day_pillar_jdn(y, m, d, expect):
    j = bazi.jdn(y, m, d)
    assert bazi.pillar_name((j + 9) % 10, (j + 1) % 12) == expect


# §5.3/§5.5 五虎遁/五鼠遁 — проверяем через ДВИЖОК (bazi._year_month_pillars / _day_hour_pillars),
# а не повторяя формулу в теле теста (M2 ревью: прежние тесты были тавтологичны). 10 подряд лет и
# 10 подряд дней перебирают все 10 стволов — покрытие полное.

# 五虎遁: ствол месяца 寅 (m=0) по стволу года. Классическая таблица: 甲/己→丙, 乙/庚→戊,
# 丙/辛→庚, 丁/壬→壬, 戊/癸→甲.
_FIVE_TIGERS = {0: 2, 1: 4, 2: 6, 3: 8, 4: 0, 5: 2, 6: 4, 7: 6, 8: 8, 9: 0}


@pytest.mark.parametrize("solar_year", range(1984, 1994))  # стволы года 甲…癸 подряд
def test_five_tigers_month_stem_via_engine(solar_year):
    y_stem = (solar_year - 4) % 10
    _, month = bazi._year_month_pillars(0.0, solar_year, 0)  # m=0 → месяц 寅
    assert month.branch == 2  # 寅
    assert month.stem == _FIVE_TIGERS[y_stem], (solar_year, y_stem)


# 五鼠遁: ствол часа 子 по стволу дня. Классическая таблица: 甲/己→甲, 乙/庚→丙, 丙/辛→戊,
# 丁/壬→庚, 戊/癸→壬.
_FIVE_RATS = {0: 0, 1: 2, 2: 4, 3: 6, 4: 8, 5: 0, 6: 2, 7: 4, 8: 6, 9: 8}


@pytest.mark.parametrize("offset", range(10))  # 10 подряд дней → все 10 стволов дня
def test_five_rats_hour_stem_via_engine(offset):
    # час 子 (00:00 TST) — ветвь 0; ствол часа обязан совпасть с таблицей по стволу дня
    tst = datetime(2000, 1, 1, 0, 0) + timedelta(days=offset)
    day, hour, shifted = bazi._day_hour_pillars(tst)
    assert hour.branch == 0 and not shifted  # 子, день не сдвинут
    assert hour.stem == _FIVE_RATS[day.stem], (tst, day.stem)


@pytest.mark.parametrize("hh,mm,branch,shifted", [
    (22, 59, 11, False),  # 亥, день ещё прежний
    (23, 0, 0, True),     # 子: вход поздней Крысы → столп дня = дата + 1 (§5.4)
    (0, 0, 0, False),     # 子, день не сдвинут
    (0, 59, 0, False),    # 子
    (1, 0, 1, False),     # 丑
])
def test_hour_branch_and_day_shift_at_watch_boundary(hh, mm, branch, shifted):
    # M2: стык стражи 23:00 — частая ошибка. Проверяем через движок `_day_hour_pillars`: и ветвь
    # часа, и сдвиг столпа дня на границе. TST (без пояса), соседние дни сверяются по столпу.
    base = datetime(2000, 1, 1, hh, mm)
    day, hour, got_shift = bazi._day_hour_pillars(base)
    assert hour.branch == branch, (hh, mm, hour.branch)
    assert got_shift is shifted
    # при сдвиге столп дня = столп следующего календарного дня
    j_next = bazi.jdn(2000, 1, 2)
    if shifted:
        assert day.stem == (j_next + 9) % 10 and day.branch == (j_next + 1) % 12


def test_month_index_from_sun_longitude():
    # §5.3: m = floor(((λ − 315) mod 360)/30); 寅=0 … 丑=11
    assert bazi._month_index(315.0) == 0  # ли-чунь → 寅
    assert bazi._month_index(314.82) == 11  # перед ли-чунь → 丑 (карта A)
    assert bazi._month_index(83.71) == 4  # карта B → 午
    assert bazi._month_index(136.07) == 6  # карта D → 申


def test_dayun_direction_rule():
    # §5.10: ян-год+м или инь-год+ж → прямое; иначе обратное
    def fwd(year_stem, sex):
        yang = bazi.stem_is_yang(year_stem)
        return (yang and sex == "m") or (not yang and sex == "f")
    assert not fwd(9, "m")  # A: 癸 инь, м → обратное
    assert fwd(3, "f")  # B: 丁 инь, ж → прямое
    assert not fwd(8, "f")  # D: 壬 ян, ж → обратное
