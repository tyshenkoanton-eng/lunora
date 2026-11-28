"""G17-S4-1: контракт слоёв интерпретации Evidence → Claim (data-model §2–3).

Минимальный, но верный подмножество доменной модели (scope S4-1, не весь §2–3):
несём ключевые поля и инварианты, остальное — по мере надобности в S4-3.
"""

import pytest

from lunora.interpret.model import (
    Claim,
    Confidence,
    Evidence,
)

# ── Evidence ────────────────────────────────────────────────────────────────

def test_evidence_minimal_ok():
    ev = Evidence(
        system="west",
        signal_refs=("w.position:Солнце",),
        semantic_axis="предъявление себя",
        axis_effect="supports",
        strength="major",
        explain_short="Солнце в своём знаке усиливает ось предъявления себя",
    )
    assert ev.system == "west"
    assert ev.axis_effect == "supports"
    assert ev.relation_effect is None
    assert ev.target_refs == ()


def test_evidence_rejects_unknown_axis_effect():
    with pytest.raises(ValueError, match="axis_effect"):
        Evidence(system="west", signal_refs=("w.position:Солнце",),
                 semantic_axis="x", axis_effect="boosts", strength="major",
                 explain_short="t")


def test_evidence_rejects_unknown_strength():
    with pytest.raises(ValueError, match="strength"):
        Evidence(system="west", signal_refs=("w.position:Солнце",),
                 semantic_axis="x", axis_effect=None, strength="huge",
                 explain_short="t")


def test_evidence_requires_signal_refs():
    with pytest.raises(ValueError, match="signal_refs"):
        Evidence(system="west", signal_refs=(), semantic_axis="x",
                 axis_effect=None, strength="minor", explain_short="t")


def test_evidence_relation_effect_requires_target():
    """Инвариант data-model §116: relation_effect != None → target_refs непустой."""
    with pytest.raises(ValueError, match="target_refs"):
        Evidence(system="west", signal_refs=("w.aspect:Солнце-Сатурн",),
                 semantic_axis="x", axis_effect=None, relation_effect="cancels",
                 strength="medium", explain_short="t")
    # с целью — ок
    ev = Evidence(system="west", signal_refs=("w.aspect:Солнце-Сатурн",),
                  semantic_axis="x", axis_effect=None, relation_effect="cancels",
                  target_refs=("ev:1",), strength="medium", explain_short="t")
    assert ev.relation_effect == "cancels"


# ── Claim ───────────────────────────────────────────────────────────────────

def test_claim_minimal_ok():
    cl = Claim(
        system="west",
        proposition="Действие запускается без внешнего разрешения",
        mechanism="инициатива не ждёт санкции",
        claim_class="capacity",
        valence="resource",
        evidence_refs=("ev:1",),
        confidence=Confidence("high", "high", "medium"),
        salience="major",
    )
    assert cl.proposition
    assert cl.method_consensus == "established"  # дефолт
    assert cl.confidence.interpretation == "medium"


def test_claim_rejects_unknown_class():
    with pytest.raises(ValueError, match="claim_class"):
        Claim(system="west", proposition="p", claim_class="vibe",
              valence="neutral", evidence_refs=("ev:1",),
              confidence=Confidence("high", "high", "high"), salience="minor")


def test_claim_rejects_unknown_valence():
    with pytest.raises(ValueError, match="valence"):
        Claim(system="west", proposition="p", claim_class="trait",
              valence="spicy", evidence_refs=("ev:1",),
              confidence=Confidence("high", "high", "high"), salience="minor")


def test_claim_requires_evidence_refs():
    """Claim без доказательств недопустим (data-model: claim ссылается на evidence)."""
    with pytest.raises(ValueError, match="evidence_refs"):
        Claim(system="west", proposition="p", claim_class="trait",
              valence="neutral", evidence_refs=(),
              confidence=Confidence("high", "high", "high"), salience="minor")


def test_claim_rejects_unknown_consensus():
    with pytest.raises(ValueError, match="method_consensus"):
        Claim(system="west", proposition="p", claim_class="trait",
              valence="neutral", evidence_refs=("ev:1",),
              confidence=Confidence("high", "high", "high"), salience="minor",
              method_consensus="maybe")


def test_confidence_rejects_unknown_level():
    with pytest.raises(ValueError, match="confidence"):
        Confidence("high", "sorta", "high")
