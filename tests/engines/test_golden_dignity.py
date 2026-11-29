"""G17-S4-2g №4 (B-7): golden §3.4 — эссенциальные достоинства по Лилли.

Закрывает пробел ревью: самый проработанный раздел спеки (§3.1–3.4) не имел ни одного golden,
только юнит с захардкоженными числами. Эталон — ПУБЛИЧНАЯ классическая таблица Лилли (Christian
Astrology, с. 115); ожидаемые значения в `dignity_lilly.yaml` (рядом с тестом) выведены вручную
из классических правил, независимо от нашего движка. Вход — (планета, знак, градус, секта), без
эфемерид и без ПДн. Файл лежит НЕ в `tests/golden/` намеренно: это не съём с внешнего сервиса
(нет скрин-доказательства), а детерминированная таблица из первоисточника public domain —
поэтому §6.2-аудит съёмов его не проверяет.
"""

import pathlib

import pytest
import yaml

from lunora.engines.western_dignity import essential_own

GOLDEN = pathlib.Path(__file__).resolve().parent / "dignity_lilly.yaml"
_DOC = yaml.safe_load(GOLDEN.read_text(encoding="utf-8"))
CASES = _DOC["cases"]
_ALLOWED_INPUT = {"id", "note", "planet", "sign", "degree", "is_day",
                  "value", "peregrine", "components"}


def test_golden_set_complete():
    ids = {c["id"] for c in CASES}
    # покрыты: обитель, экзальтация, триплицитет день/ночь, терм, фас, изгнание, падение, перегрин
    assert {
        "GW-DIG-01-domicile-triplicity", "GW-DIG-02-exaltation-face",
        "GW-DIG-03-fall-offset", "GW-DIG-04-detriment-with-term",
        "GW-DIG-05-peregrine", "GW-DIG-06-sect-night", "GW-DIG-07-sect-day-peregrine",
    } <= ids


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_case_has_no_personal_data(case):
    # во входе golden — только фиксированные позиции и ожидания, никаких ПДн
    assert set(case) <= _ALLOWED_INPUT


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_dignity_matches_lilly(case):
    r = essential_own(case["planet"], case["sign"], case["degree"], is_day=case["is_day"])
    assert r is not None, case["id"]
    assert r.value == case["value"], (case["id"], case["note"], r.components)
    assert r.peregrine == case["peregrine"], case["id"]
    assert r.components == case["components"], (case["id"], r.components)
