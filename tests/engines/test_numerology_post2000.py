"""G17-S4-2d: квадрат Пифагора «после 2000» (Александров, «Даты и судьбы», стр. 51–55).

Базовый квадрат для дат 2000+ считается (рабочие числа совпали с книгой на примере 01.01.2000:
4 4 2 2 → 11 / 222 / 44). Сверх базы — оверлей «потенциалов»: тысячелетие делится на 5 периодов
по 200 лет, линия с ≥N цифрами даёт одну опциональную доп. цифру (N = номер периода). Это НЕ
единый квадрат — книга приводит несколько вариантов на один пример; отдаём уровень линий со
стабильностью `convention`. Полный текст книги в движок/репо не входит — только арифметика.
"""

from datetime import date

from lunora.engines import numerology as num


def test_period_n_five_200year_periods():
    # тысячелетие ÷ 5 периодов по 200 лет; N = номер периода
    assert num._period_n(2000) == 1  # первый период нового тысячелетия (2000–2199)
    assert num._period_n(2199) == 1
    assert num._period_n(2200) == 2
    assert num._period_n(1900) == 5  # ХХ век — пятый период 2-го тысячелетия
    assert num._period_n(1986) == 5
    assert num._period_n(999) == 5


def test_01012000_base_square_matches_book():
    # стр. 51: 1 1 2000 → рабочие 4 4 2 2 → база 11 / 222 / 44
    r = num.calculate(birth_date=date(2000, 1, 1))
    assert r["WORK"].value == [4, 4, 2, 2]
    assert r["CELLS"].value == [2, 3, 0, 2, 0, 0, 0, 0, 0]  # 1→2, 2→3, 4→2
    assert r["PSYCHOMATRIX"].is_computed
    assert r["PSYCHOMATRIX"].detail["era"] == "post2000"


def test_01012000_potentials_qualifying_lines():
    # стр. 53–54: период 1 → порог N=1; линии с ≥1 цифрой дают опциональную доп. цифру.
    # Пустые линии (3-я строка, 3-й столбец, плотская диагональ 3-5-7) не дают ничего.
    r = num.calculate(birth_date=date(2000, 1, 1))
    pot = r["POTENTIALS"]
    assert pot.stability == "convention"  # возможность, не факт
    assert pot.value["threshold"] == 1
    assert sorted(pot.value["qualifying"]) == [
        "LINE_COL_1", "LINE_COL_2", "LINE_DIAG_DOWN", "LINE_ROW_1", "LINE_ROW_2",
    ]
    # духовная диагональ 1-5-9 квалифицируется (в ней цифра 1), плотская 3-5-7 — нет
    assert "LINE_DIAG_DOWN" in pot.value["qualifying"]
    assert "LINE_DIAG_UP" not in pot.value["qualifying"]
    assert "LINE_ROW_3" not in pot.value["qualifying"]


def test_14072015_dense_square_all_lines_qualify():
    r = num.calculate(birth_date=date(2015, 7, 14))
    assert r["WORK"].value == [20, 2, 18, 9]
    assert r["CELLS"].value == [3, 3, 0, 1, 1, 0, 1, 1, 1]
    assert r["PSYCHOMATRIX"].detail["era"] == "post2000"
    pot = r["POTENTIALS"]
    assert pot.value["threshold"] == 1
    # при N=1 квалифицируется каждая непустая линия — здесь все восемь
    assert sorted(pot.value["qualifying"]) == sorted(num.LINES)


def test_classic_date_unchanged_era_and_threshold():
    # до 2000 — классика (era=classic), порог периода 5 = прежний порог «сильной линии»
    r = num.calculate(birth_date=date(1986, 3, 17))
    assert r["PSYCHOMATRIX"].is_computed
    assert r["PSYCHOMATRIX"].detail["era"] == "classic"
    assert r["CELLS"].is_computed  # база считалась и раньше
    assert r["POTENTIALS"].value["threshold"] == 5


def test_snapshot_exposes_era_and_potentials():
    snap = num.snapshot(num.calculate(birth_date=date(2000, 1, 1)))
    assert snap["PSYCHOMATRIX.era"] == "post2000"
    assert snap["POTENTIALS.threshold"] == 1
    assert "LINE_DIAG_DOWN" in snap["POTENTIALS.qualifying"]


def test_degenerate_post2000_date_fails_closed():
    # разрежённая дата с вырожденным доп. числом (w3≤0) — метод не определён, явный not_computed
    # 03.01.2000: сумма цифр 6, первая цифра дня 3 → w3 = 6 − 6 = 0 → квадрат не выдаётся
    r = num.calculate(birth_date=date(2000, 1, 3))
    assert r["PSYCHOMATRIX"].not_computed == "rule_not_formalized"
    assert r["CELLS"].not_computed == "rule_not_formalized"
