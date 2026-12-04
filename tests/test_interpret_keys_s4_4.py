"""G17-S4-4a: резолвер факторов карты → ключи таблиц.

Тесты раньше кода. Фикстура — реальная форма `chart_to_dict(FullChart)` (как в
`test_interpret_portrait_s4`), чтобы не зависеть от эфемерид. Проверяем:
  - резолвер покрывает все четыре школы;
  - КАЖДЫЙ выведенный ключ существует в своей таблице (не выдумываем);
  - факты обобщённые, без ПДн (нет латиницы/дат/телефонов в описании);
  - детерминизм (один вход → один и тот же порядок).
"""

import re

from lunora.interpret.keys import FactorKey, resolve_keys
from lunora.interpret.tables import available_schools, load_table
from lunora.llm.pii import find_pii


def _p(name, sign, house):
    return {"name": name, "sign": sign, "degree_in_sign": 10.0,
            "house": house, "house_whole": house, "stability": "stable"}


CHART = {
    "western": {
        "planets": [
            _p("Солнце", "Телец", 9), _p("Луна", "Козерог", 5),
            _p("Меркурий", "Телец", 9), _p("Венера", "Рак", 11),
            _p("Марс", "Лев", 12), _p("Юпитер", "Рак", 11),
            _p("Сатурн", "Козерог", 5), _p("Уран", "Козерог", 4),
            _p("Нептун", "Козерог", 4), _p("Плутон", "Скорпион", 3),
            _p("Раху", "Водолей", 6),
        ],
        "asc": {"sign": "Дева", "longitude": 165.0, "stability": "stable"},
        "mc": {"sign": "Близнецы", "longitude": 75.0, "stability": "stable"},
        "aspects": [
            {"planet1": "Солнце", "planet2": "Луна", "aspect_type": "trine", "orb": 1.2},
            {"planet1": "Венера", "planet2": "Марс", "aspect_type": "square", "orb": 2.0},
        ],
    },
    "vedic": {
        "planets": [
            _p("Сурья", "Вришабха", 10), _p("Чандра", "Макара", 6),
            _p("Мангала", "Симха", 1), _p("Будха", "Вришабха", 10),
            _p("Раху", "Кумбха", 7), _p("Кету", "Симха", 1),
        ],
        "lagna_sign": "Симха",
        "moon_nakshatra": {"name": "Уттара-Ашадха", "pada": 2, "lord": "Сурья"},
        "active_maha": "Раху",
        "yogas": [],
    },
    "chinese": {
        "day_master": "庚", "day_master_element": "Металл",
        "month_pillar": {"stem": "辛", "branch": "巳"},
        "day_pillar": {"stem": "庚", "branch": "午"},
        "ten_gods": [
            {"position": "year.stem", "source": "manifest", "stem": "庚", "god": "比肩"},
            {"position": "month.stem", "source": "manifest", "stem": "辛", "god": "劫财"},
            {"position": "hour.stem", "source": "manifest", "stem": "癸", "god": "伤官"},
        ],
    },
    "numerology": {
        "life_path": 3, "birthday_number": 6,
        "name_numbers": {
            "expression": {"value": 6}, "heart": {"value": 8},
            "persona": {"value": 7}, "maturity": {"value": 9},
        },
        "pythagoras": {"cells": {"1": 3, "2": 1, "3": 2, "4": 0, "5": 2,
                                 "6": 0, "7": 0, "8": 1, "9": 2}},
    },
}

_TABLES = {s: load_table(s) for s in available_schools()}


def test_covers_all_four_schools():
    keys = resolve_keys(CHART, _TABLES)
    schools = {k.school for k in keys}
    assert schools == {"western", "vedic", "bazi", "numerology"}, schools
    assert len(keys) >= 30, len(keys)


def test_every_resolved_key_exists_in_its_table():
    for fk in resolve_keys(CHART, _TABLES):
        assert isinstance(fk, FactorKey)
        assert fk.key in _TABLES[fk.school].by_key(), f"ключ без ячейки: {fk.key}"


def test_expected_anchor_keys_present():
    got = {k.key for k in resolve_keys(CHART, _TABLES)}
    # знак/дом Солнца, угол, узел, аспект, веда, Ба-Цзы, нумерология
    for expected in (
        "western.sign.sun.2", "western.sun.9", "western.asc.6", "western.node.sign.11",
        "western.aspect.sun.moon.trine", "vedic.lagna.5", "vedic.nakshatra.moon.21",
        "vedic.dasha.rahu", "bazi.day_master.geng", "bazi.ten_god.friend",
        "bazi.dm_season.geng.summer", "bazi.day_pillar.7",
        "numerology.life_path.3", "numerology.soul.8", "numerology.pythagorean.quantity.1",
    ):
        assert expected in got, f"ждали ключ {expected}, нет среди {sorted(got)[:5]}…"


def test_no_pii_in_placement():
    latin = re.compile(r"[A-Za-z]")
    for fk in resolve_keys(CHART, _TABLES):
        assert not find_pii(fk.placement), (fk.key, fk.placement)
        assert not latin.search(fk.placement), (fk.key, fk.placement)


def test_deterministic_order():
    a = [k.key for k in resolve_keys(CHART, _TABLES)]
    b = [k.key for k in resolve_keys(CHART, _TABLES)]
    assert a == b
    assert len(a) == len(set(a)), "дубликаты ключей"
