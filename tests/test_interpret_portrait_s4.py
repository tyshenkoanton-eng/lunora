"""G17-S4-0: слой интерпретации читает реальную форму продуктовой карты и
говорит каноническим голосом.

Два хвоста, которые закрывает слайс:
  1) западная карта не доходила до текста — `interpret` ждал список планет с
     английскими именами, а карта хранит словарь по кириллическим именам;
  2) детерминированные строки были на «ты», в женском роде, с латиницей.

Фикстуры — реальная форма `chart_to_dict` (планеты словарём по русским именам,
знак — английский код движка; нумерология — `values.LIFE_PATH.value`).
"""

import re

from lunora.interpret.planets import PLANET_INTERPRETATIONS
from lunora.interpret.portrait import (
    build_interpretation_blocks,
    build_portrait_prompt,
)

# ── Реальная форма карты (как её отдаёт chart_to_dict) ──────────────────────

def _p(name, sign, deg, house):
    return {
        "name": name, "longitude": 0.0, "sign": sign, "degree_in_sign": deg,
        "house": house, "house_whole": house, "stability": "stable", "retrograde": False,
    }


REAL_CHART = {
    "western": {
        "planets": [
            _p("Солнце", "Лев", 15.2, 5),
            _p("Луна", "Скорпион", 13.42, 8),
            _p("Меркурий", "Рак", 28.0, 4),
            _p("Венера", "Водолей", 10.1, 11),
            _p("Марс", "Телец", 15.0, 2),
            # высшая планета без текста интерпретации — не должна давать блок
            _p("Юпитер", "Весы", 20.0, 7),
        ],
        "asc": {"sign": "Рак", "longitude": 100.0},
        "mc": {"sign": "Овен", "longitude": 10.0},
    },
    "chinese": {
        "year_animal": "Свинья",
        "day_master": "Гэн",
        "day_master_element": "Металл",
        "day_master_yin_yang": "Ян",
    },
    "numerology": {"life_path": 7, "birthday_number": 23},
}


def test_western_placements_reach_blocks():
    """Западные положения из реальной карты доходят до блоков портрета."""
    blocks = build_interpretation_blocks(REAL_CHART)
    names = [b["planet"] for b in blocks]
    # пять тел с интерпретацией, в каноническом порядке
    assert names == ["Солнце", "Луна", "Меркурий", "Венера", "Марс"]
    for b in blocks:
        assert b["text"], f"пустой текст для {b['planet']}"
        assert b["sign_ru"] and b["symbol"], "знак без подписи или символа"
        assert b["planet_ru"] == b["planet"]
    # дом берётся из цельнознакового
    sun = next(b for b in blocks if b["planet"] == "Солнце")
    assert sun["house"] == 5
    assert sun["sign"] == "Лев" and sun["sign_ru"] == "Лев"
    assert sun["symbol"] == "♌"


def test_portrait_prompt_has_western_bazi_numerology():
    """Промпт портрета несёт западные тексты, строку Ба-Цзы и число пути."""
    blocks = build_interpretation_blocks(REAL_CHART)
    prompt = build_portrait_prompt(blocks, REAL_CHART)
    assert "**Солнце в Лев**" in prompt
    assert "год Свинья" in prompt
    assert "стихия дневного мастера — Металл" in prompt
    assert "число жизненного пути — 7" in prompt


def test_empty_western_gives_no_blocks():
    """Нет западной карты — нет блоков (портрет отдаст заглушку)."""
    assert build_interpretation_blocks({"western": {}}) == []
    assert build_interpretation_blocks({}) == []


# ── Голос: «вы», нейтрально по роду, только кириллица ───────────────────────

_TY = re.compile(r"(?i)\b(ты|тебя|тебе|тобой|тобою|твой|тво[яеёю]|тво[ие]\w*)\b")
_LATIN = re.compile(r"[A-Za-z]")
# Родовые формы в адрес человека (пол неизвестен). Берём формы, которые в
# нашем тексте означали бы обращение к пользователю, а не третье лицо:
# женский род единственного числа и явные «вы был/была/родилась».
_GENDERED = (
    "сама", "рождённая", "рождённый", "склонна", "склонен",
    "уверена", "ранима", "привыкла", "способна", "должна",
    "вы был", "вы была", "родилась", "родился",
)


def _all_texts() -> list[tuple[str, str, str]]:
    out = []
    for planet, by_sign in PLANET_INTERPRETATIONS.items():
        for sign, text in by_sign.items():
            out.append((planet, sign, text))
    return out


def test_voice_no_ty_address():
    for planet, sign, text in _all_texts():
        m = _TY.search(text)
        assert m is None, f"обращение на «ты» в {planet}/{sign}: {m.group() if m else ''}"


def test_voice_no_latin():
    for planet, sign, text in _all_texts():
        m = _LATIN.search(text)
        assert m is None, f"латиница в {planet}/{sign}: {m.group() if m else ''}"


def test_voice_gender_neutral():
    for planet, sign, text in _all_texts():
        low = text.lower()
        for marker in _GENDERED:
            assert marker not in low, f"родовая форма «{marker.strip()}» в {planet}/{sign}"


def test_every_interpreted_planet_covers_all_signs():
    """Каждое интерпретируемое тело покрывает все 12 знаков."""
    for planet, by_sign in PLANET_INTERPRETATIONS.items():
        assert len(by_sign) == 12, f"{planet}: знаков {len(by_sign)}"
