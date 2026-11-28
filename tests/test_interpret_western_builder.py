"""G17-S4-1 шаг 2: western-builder — западные сигналы → Evidence → Claim.

Порядок строго `signals → evidence → claims` (data-model §45). Сигналы строим
напрямую из `Result` (без эфемерид), чтобы тест был быстрым и детерминированным.
"""

from datetime import date, time

from lunora.calc.engine import resolve_moment
from lunora.calc.types import BirthData, BirthTimePrecision
from lunora.engines import western as we
from lunora.engines.numerology import FullName
from lunora.engines.result import Result, Rule
from lunora.interpret.planets import PLANET_INTERPRETATIONS
from lunora.interpret.western_builder import (
    AXIS,
    CLAIM_CLASS_BY_PLANET,
    western_claims,
    western_evidence,
)


def _pos(body: str, sign: str, stability: str = "stable") -> Result:
    return Result.computed(
        Rule("w.position", "0.1.0"), sign, stability=stability,
        body=body, longitude=0.0, house_whole=1, house_placidus=1, retrograde=False,
    )


def _dig(body, value, components, *, peregrine=False, stability="stable") -> Result:
    return Result.computed(
        Rule("w.dignity.essential_own", "0.1.0"), value, stability=stability,
        body=body, peregrine=peregrine, components=components,
    )


def _signals() -> list[Result]:
    return [
        _pos("Солнце", "Рак"),
        _pos("Луна", "Овен"),
        _pos("Меркурий", "Лев"),
        _pos("Венера", "Близнецы", stability="range"),
        _pos("Марс", "Телец"),
        _pos("Юпитер", "Весы"),   # не личная планета — без текста/Evidence
        Result.missing(Rule("w.angle.asc", "0.1.0"), "no_birth_time"),
    ]


def test_evidence_covers_only_personal_planets():
    ev = western_evidence(_signals())
    bodies = [e.signal_refs[0] for e in ev]
    assert bodies == [
        "w.position:Солнце", "w.position:Луна", "w.position:Меркурий",
        "w.position:Венера", "w.position:Марс",
    ]
    for e in ev:
        assert e.system == "west"
        assert e.axis_effect == "supports"
        assert e.strength == "major"
        body = e.signal_refs[0].split(":", 1)[1]
        assert e.semantic_axis == AXIS[body]
        assert e.explain_short


def test_claims_carry_interpretation_and_class():
    signals = _signals()
    ev = western_evidence(signals)
    claims = western_claims(signals, ev)
    assert len(claims) == 5
    by_ref = {c.evidence_refs[0]: c for c in claims}
    sun = by_ref["w.position:Солнце"]
    assert sun.proposition == PLANET_INTERPRETATIONS["Солнце"]["Рак"]
    assert sun.claim_class == CLAIM_CLASS_BY_PLANET["Солнце"]
    assert sun.valence == "neutral"
    assert sun.method_consensus == "established"
    # устойчивость знака → уверенность расчёта
    assert sun.confidence.calculation == "high"
    venus = by_ref["w.position:Венера"]
    assert venus.confidence.calculation == "medium"  # range
    assert venus.proposition == PLANET_INTERPRETATIONS["Венера"]["Близнецы"]


def test_claims_reference_existing_evidence():
    signals = _signals()
    ev = western_evidence(signals)
    claims = western_claims(signals, ev)
    ev_refs = {e.signal_refs[0] for e in ev}
    for c in claims:
        assert c.evidence_refs[0] in ev_refs


def test_no_claim_without_interpretation_text():
    """Положение без текста трактовки не даёт Claim (не выдумываем смысл)."""
    signals = [_pos("Солнце", "НесуществующийЗнак")]
    ev = western_evidence(signals)
    assert len(ev) == 1          # Evidence структурный — есть
    assert western_claims(signals, ev) == []  # Claim — нет текста, нет claim


# ── S4-2a шаг 3: вес по эссенциальному баллу ─────────────────────────────────────

def test_dignity_resource_marks_axis_supports_and_valence_resource():
    # Марс в Скорпионе: обитель+5, триплицитет+3 = 8 → ось-ресурс, сильный вклад.
    signals = [_pos("Марс", "Скорпион"),
               _dig("Марс", 8, {"domicile": 5, "triplicity": 3})]
    ev = {e.signal_refs[0].split(":", 1)[1]: e for e in western_evidence(signals)}["Марс"]
    assert ev.axis_effect == "supports" and ev.strength == "major"
    assert ev.signal_refs == ("w.position:Марс", "w.dignity.essential_own:Марс")
    claim = western_claims(signals, western_evidence(signals))[0]
    assert claim.valence == "resource" and claim.salience == "major"


def test_dignity_debility_marks_axis_weakens_and_valence_tension():
    # Солнце в Водолее: изгнание −5 → ось ослаблена, напряжение.
    signals = [_pos("Солнце", "Водолей"),
               _dig("Солнце", -5, {"detriment": -5}, peregrine=True)]
    ev = western_evidence(signals)[0]
    assert ev.axis_effect == "weakens" and ev.strength == "major"
    claim = western_claims(signals, [ev])[0]
    assert claim.valence == "tension" and claim.salience == "major"


def test_pure_peregrine_is_weak_neutral_not_debility():
    # Перегрин без изгнания/падения: балл −5 — конвенция, не сила оси → нейтрально, слабо.
    signals = [_pos("Луна", "Овен"), _dig("Луна", -5, {}, peregrine=True)]
    ev = western_evidence(signals)[0]
    assert ev.axis_effect == "supports" and ev.strength == "minor"
    assert western_claims(signals, [ev])[0].valence == "neutral"


def test_range_dignity_falls_back_to_structural_default():
    # Балл-range (секта неопределена) → структурный дефолт, без ложной силы.
    signals = [_pos("Венера", "Козерог"),
               _dig("Венера", [-5, 3], {}, stability="range")]
    ev = western_evidence(signals)[0]
    assert ev.axis_effect == "supports" and ev.strength == "major"
    assert western_claims(signals, [ev])[0].valence == "neutral"


def test_no_dignity_signal_keeps_structural_default():
    # Обратная совместимость: сигналов достоинства нет → supports/major/neutral.
    signals = [_pos("Меркурий", "Лев")]
    ev = western_evidence(signals)[0]
    assert ev.axis_effect == "supports" and ev.strength == "major"
    assert ev.signal_refs == ("w.position:Меркурий",)
    assert western_claims(signals, [ev])[0].valence == "neutral"


def test_builder_on_real_engine_signals():
    """Сквозняк на реальных эфемеридах: движок → signals → Evidence → Claim."""
    bd = BirthData(
        birth_date=date(1990, 7, 14), birth_time=time(14, 30),
        precision=BirthTimePrecision.EXACT, lat=55.75, lon=37.62,
        timezone="Europe/Moscow", sex="f",
        full_name=FullName(surname="Тест", given="Тест", patronymic="Тест"),
    )
    moment = resolve_moment(bd)
    ch = we.chart(moment, bd.lat, bd.lon)
    signals = we.signals(ch)
    ev = western_evidence(signals)
    claims = western_claims(signals, ev)
    assert len(ev) == 5
    assert len(claims) == 5
    for c in claims:
        body = c.evidence_refs[0].split(":", 1)[1]
        assert c.proposition in PLANET_INTERPRETATIONS[body].values()
