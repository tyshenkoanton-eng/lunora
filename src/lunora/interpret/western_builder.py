"""Western-builder: западные сигналы движка → `Evidence` → `Claim` (S4-1).

Порядок строго `signals → evidence → claims` (data-model §45). На этом шаге —
личные планеты (Солнце/Луна/Меркурий/Венера/Марс): их положения в знаке дают
по одному структурному `Evidence` (ось смысла планеты) и по одному `Claim`,
чья `proposition` берётся из таблицы трактовок `interpret/planets.py`.

Границы (не раздуваем, урок S1):
  - только позиционные сигналы личных планет; аспекты, дома, высшие планеты — S4-3;
  - `proposition` пока = текст прототипа из `planets.py`. Это мост: по методу
    Антона (2026-11-28) смысл ячеек собирается из 2–3 источников своим текстом;
    сюда он подключается через ту же `planets.py` по мере наполнения (S4-3).

S4-2a шаг 3 — вес по эссенциальному баллу (§3.4). Сигнал `w.dignity.essential_own`
на личной планете задаёт `axis_effect`/`strength` у `Evidence` и `valence`/`salience`
у `Claim`: достоинство → ось-ресурс (supports), изгнание/падение → ось ослаблена
(weakens, tension), перегрин — слабый нейтральный вклад. Балл-`range` (секта
неопределена) или отсутствие сигнала → структурный дефолт (supports/major/neutral).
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


def _dignities(signals: list[Result]) -> dict[str, Result]:
    """Эссенциальный балл личных планет: имя → Result `w.dignity.essential_own`."""
    out: dict[str, Result] = {}
    for r in signals:
        if r.rule.id != "w.dignity.essential_own" or not r.is_computed:
            continue
        body = r.detail.get("body")
        if body in AXIS:
            out[body] = r
    return out


def _weight(dignity: Result | None) -> tuple[str, str, str]:
    """(axis_effect, strength, valence) по эссенциальному баллу (§3.4).

    Нет сигнала или балл-`range` (секта неопределена) → структурный дефолт.
    Перегрин без дебилитации — слабый нейтральный вклад (балл −5 здесь не сила оси,
    а конвенция подсчёта). Иначе знак балла задаёт ресурс/напряжение, величина — силу.
    """
    if dignity is None or dignity.stability == "range":
        return "supports", "major", "neutral"
    comp = dignity.detail.get("components", {})
    has_debility = "detriment" in comp or "fall" in comp
    if dignity.detail.get("peregrine") and not has_debility:
        return "supports", "minor", "neutral"
    value = dignity.value
    if value > 0:
        strength = "major" if value >= 4 else "medium" if value >= 2 else "minor"
        return "supports", strength, "resource"
    if value < 0:
        strength = "major" if value <= -4 else "medium" if value <= -2 else "minor"
        return "weakens", strength, "tension"
    return "supports", "minor", "neutral"


_TONE = {"resource": "усиливает", "tension": "ослабляет", "neutral": "держит"}


def western_evidence(signals: list[Result]) -> list[Evidence]:
    """Структурный `Evidence` на каждое положение личной планеты, со взвешиванием по
    эссенциальному баллу (§3.4). Балл ссылается как второй `signal_ref`, когда он есть."""
    pos = _positions(signals)
    dig = _dignities(signals)
    evidence: list[Evidence] = []
    for body in _PERSONAL:
        r = pos.get(body)
        if r is None:
            continue
        axis_effect, strength, valence = _weight(dig.get(body))
        refs = (f"w.position:{body}",)
        if body in dig:
            refs += (f"w.dignity.essential_own:{body}",)
        evidence.append(
            Evidence(
                system="west",
                signal_refs=refs,
                semantic_axis=AXIS[body],
                axis_effect=axis_effect,
                strength=strength,
                explain_short=(
                    f"{body} в знаке «{r.value}» {_TONE[valence]} ось «{AXIS[body]}»."
                ),
            )
        )
    return evidence


def western_claims(signals: list[Result], evidence: list[Evidence]) -> list[Claim]:
    """`Claim` на каждый `Evidence`, у которого есть текст трактовки в `planets.py`.

    Положение без текста (неизвестный знак) `Claim` не даёт — смысл не выдумываем.
    """
    pos = _positions(signals)
    dig = _dignities(signals)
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
        _, strength, valence = _weight(dig.get(body))
        claims.append(
            Claim(
                system="west",
                proposition=text,
                claim_class=CLAIM_CLASS_BY_PLANET[body],
                valence=valence,
                evidence_refs=(ev.signal_refs[0],),
                confidence=Confidence(data="high", calculation=calc, interpretation="high"),
                salience=strength,
                method_consensus="established",
            )
        )
    return claims
