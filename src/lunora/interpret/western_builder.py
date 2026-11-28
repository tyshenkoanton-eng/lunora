"""Western-builder: западные сигналы движка → `Evidence` → `Claim` (S4-1).

Порядок строго `signals → evidence → claims` (data-model §45). На этом шаге —
личные планеты (Солнце/Луна/Меркурий/Венера/Марс): их положения в знаке дают
по одному структурному `Evidence` (ось смысла планеты) и по одному `Claim`,
чья `proposition` берётся из таблицы трактовок `interpret/planets.py`.

Границы S4-1 (не раздуваем, урок S1):
  - только позиционные сигналы личных планет; аспекты, дома, высшие планеты и
    веса по достоинствам (баллы Лилли) — S4-2/S4-3;
  - `proposition` пока = текст прототипа из `planets.py`. Это мост: по методу
    Антона (2026-11-28) смысл ячеек собирается из 2–3 источников своим текстом;
    сюда он подключается через ту же `planets.py` по мере наполнения (S4-3);
  - `valence=neutral` и `axis_effect=supports` — структурный дефолт; знак оси
    (ресурс/напряжение, ослабление) появляется с достоинствами в S4-2.
"""

from __future__ import annotations

from lunora.engines.result import Result
from lunora.interpret.model import Claim, Confidence, Evidence
from lunora.interpret.planets import PLANET_INTERPRETATIONS

# Личные планеты и их смысловые оси (data-model: semantic_axis).
AXIS: dict[str, str] = {
    "Солнце": "самость и предъявление себя",
    "Луна": "эмоции и потребность в безопасности",
    "Меркурий": "мышление и речь",
    "Венера": "отношения и ценности",
    "Марс": "действие и воля",
}

# Класс утверждения по планете (data-model: claim_class).
CLAIM_CLASS_BY_PLANET: dict[str, str] = {
    "Солнце": "trait",
    "Луна": "motivation",
    "Меркурий": "capacity",
    "Венера": "relational_pattern",
    "Марс": "capacity",
}

_PERSONAL = tuple(AXIS)  # порядок вывода = порядок осей


def _positions(signals: list[Result]) -> dict[str, Result]:
    """Позиционные сигналы личных планет: имя → Result (посчитанные)."""
    out: dict[str, Result] = {}
    for r in signals:
        if r.rule.id != "w.position" or not r.is_computed:
            continue
        body = r.detail.get("body")
        if body in AXIS:
            out[body] = r
    return out


def western_evidence(signals: list[Result]) -> list[Evidence]:
    """Структурный `Evidence` на каждое положение личной планеты (порядок осей)."""
    pos = _positions(signals)
    evidence: list[Evidence] = []
    for body in _PERSONAL:
        r = pos.get(body)
        if r is None:
            continue
        evidence.append(
            Evidence(
                system="west",
                signal_refs=(f"w.position:{body}",),
                semantic_axis=AXIS[body],
                axis_effect="supports",
                strength="major",
                explain_short=f"{body} в знаке «{r.value}» задаёт тон оси «{AXIS[body]}».",
            )
        )
    return evidence


def western_claims(signals: list[Result], evidence: list[Evidence]) -> list[Claim]:
    """`Claim` на каждый `Evidence`, у которого есть текст трактовки в `planets.py`.

    Положение без текста (неизвестный знак) `Claim` не даёт — смысл не выдумываем.
    """
    pos = _positions(signals)
    claims: list[Claim] = []
    for ev in evidence:
        body = ev.signal_refs[0].split(":", 1)[1]
        r = pos.get(body)
        if r is None:
            continue
        text = PLANET_INTERPRETATIONS.get(body, {}).get(r.value)
        if not text:
            continue
        calc = "high" if r.stability == "stable" else "medium"
        claims.append(
            Claim(
                system="west",
                proposition=text,
                claim_class=CLAIM_CLASS_BY_PLANET[body],
                valence="neutral",
                evidence_refs=(ev.signal_refs[0],),
                confidence=Confidence(data="high", calculation=calc, interpretation="high"),
                salience="major",
                method_consensus="established",
            )
        )
    return claims
