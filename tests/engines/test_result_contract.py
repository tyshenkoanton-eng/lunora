"""G17-S2: минимальный контракт результата движка (решение Антона №5, 2026-11-21).

Каждая величина движка — `Result`: значение, правило (`rule_id` + версия), `stability`,
либо `not_computed` с причиной из ENGINE-SPEC §1.2. Полный `Signal` с голосованием — S4.
"""

import pytest

from lunora.engines import NOT_COMPUTED_REASONS, STABILITY_TAGS, Result, Rule


def test_reason_and_stability_vocabularies_match_spec():
    # ENGINE-SPEC §1.2: причины not_computed; ARCHITECTURE §4.5 + convention
    assert {
        "no_birth_time",
        "no_place",
        "no_sex",
        # G17-S2f (F04/F09): контур имени нумерологии — обязательное ФИО, но вырожденные
        # и неподдержанные случаи оформляются явным not_computed, не computed(None)
        "no_name",
        "no_vowels",
        "no_consonants",
        "name_not_supported",
        "not_applicable_latitude",
        "rule_not_formalized",
        "out_of_v1",
        "table_not_verified",
        # §1.4 детерминизм: дата расчёта приходит параметром; без неё активная даша/период
        # не считается (сама последовательность — да).
        "no_as_of_date",
    } == NOT_COMPUTED_REASONS
    assert {"stable", "range", "undetermined", "convention"} == STABILITY_TAGS


def test_computed_result_carries_rule_and_stability():
    r = Result.computed(Rule("num.life_path", "0.1.0"), 8)
    assert r.value == 8
    assert r.rule.id == "num.life_path" and r.rule.version == "0.1.0"
    assert r.stability == "stable"
    assert r.not_computed is None
    assert r.is_computed


def test_not_computed_result_has_reason_and_no_value():
    r = Result.missing(Rule("num.psychomatrix", "0.1.0"), "rule_not_formalized")
    assert r.value is None
    assert r.not_computed == "rule_not_formalized"
    assert not r.is_computed


def test_computed_none_is_forbidden():
    # F09: частичный результат под видом посчитанного запрещён — только явный not_computed
    with pytest.raises(ValueError, match="None"):
        Result.computed(Rule("num.maturity", "0.1.0"), None)


def test_unknown_reason_rejected():
    with pytest.raises(ValueError):
        Result.missing(Rule("x", "0.1.0"), "guessed")


def test_unknown_stability_rejected():
    with pytest.raises(ValueError):
        Result.computed(Rule("x", "0.1.0"), 1, stability="maybe")


def test_value_and_reason_are_exclusive():
    with pytest.raises(ValueError):
        Result(rule=Rule("x", "0.1.0"), value=1, not_computed="out_of_v1")


def test_rule_version_is_semver():
    with pytest.raises(ValueError):
        Rule("x", "v1")


def test_result_is_immutable():
    r = Result.computed(Rule("x", "0.1.0"), 1)
    with pytest.raises(AttributeError):
        r.value = 2  # type: ignore[misc]


# ── типизированный допуск к голосованию + инварианты (ревью S4-2 B-03/M-10) ──


def test_empty_computed_without_value_or_reason_rejected():
    # M-10: прямой конструктор не должен давать «пустое посчитанное» (value None без not_computed)
    with pytest.raises(ValueError, match="M-10"):
        Result(rule=Rule("x", "0.1.0"))


def test_canonical_result_votes_by_default():
    r = Result.computed(Rule("w.position", "0.1.0"), "Лев")
    assert r.method_status == "canonical" and r.can_vote is True


def test_experimental_rule_defaults_to_no_vote():
    r = Result.computed(Rule("bz.dm.class", "0.1.0"), "strong",
                        stability="convention", method_status="experimental")
    assert r.can_vote is False


def test_experimental_cannot_be_forced_to_vote():
    with pytest.raises(ValueError, match="experimental"):
        Result.computed(Rule("bz.dm.class", "0.1.0"), "strong",
                        method_status="experimental", can_vote=True)


def test_canonical_rule_may_be_marked_non_voting():
    # да-юнь: правило каноническое, но даты грубые → явный can_vote=False допустим
    r = Result.computed(Rule("v.dasha.vimshottari", "0.1.0"), "Будха",
                        stability="range", can_vote=False)
    assert r.can_vote is False and r.method_status == "canonical"


def test_not_computed_does_not_vote():
    r = Result.missing(Rule("x", "0.1.0"), "no_birth_time")
    assert r.can_vote is False


def test_unknown_method_status_rejected():
    with pytest.raises(ValueError, match="method_status"):
        Result.computed(Rule("x", "0.1.0"), 1, method_status="guessed")
