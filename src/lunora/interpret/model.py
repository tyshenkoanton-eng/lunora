"""Контракт слоёв интерпретации: `Evidence` → `Claim` (data-model §2–3).

Минимальное, но верное подмножество доменной модели для S4-1. Несём ключевые
поля и инварианты; полный набор полей (semantic_coordinates, surface_policy,
CellBundle и т. д.) добавляется по мере надобности в S4-3, не раньше (scope).

Порядок вывода строго `signals → evidence → claims` (data-model §45): `Claim`
хранит ссылки на `Evidence`, но собирается после него.

- **Signal** — что рассчитано (слой `engines.*.signals()`), без интерпретации.
- **Evidence** — что сигнал значит ВНУТРИ методики: сила, ось, условия, отмены.
- **Claim** — одно показываемое утверждение о человеке, со ссылками на evidence.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# Домены значений (data-model §2–3).
SYSTEMS = frozenset({"west", "vedic", "bazi", "numerology"})
STRENGTH = frozenset({"major", "medium", "minor"})
AXIS_EFFECT = frozenset({"supports", "weakens", "contextualizes", "activates"})
RELATION_EFFECT = frozenset({"modifies", "cancels"})
VALENCE = frozenset({"resource", "tension", "neutral"})
CLAIM_CLASS = frozenset(
    {
        "trait", "motivation", "capacity", "tension", "resource",
        "preference", "relational_pattern", "work_pattern",
        "temporal_activation", "transition",
    }
)
CONSENSUS = frozenset({"established", "contested"})
CONF_LEVEL = frozenset({"low", "medium", "high"})


@dataclass(frozen=True, slots=True)
class Confidence:
    """Три независимых вида уверенности (data-model §175). НЕ одно число/процент.

    - `data` — надёжность исходных данных;
    - `calculation` — устойчивость результата при этих данных и методике;
    - `interpretation` — поддержан ли вывод доказательствами внутри системы.
    """

    data: str
    calculation: str
    interpretation: str

    def __post_init__(self) -> None:
        for name in ("data", "calculation", "interpretation"):
            val = getattr(self, name)
            if val not in CONF_LEVEL:
                raise ValueError(f"confidence.{name} не из {sorted(CONF_LEVEL)}: {val!r}")


@dataclass(frozen=True, slots=True)
class Evidence:
    """Значение сигнала внутри выбранной методики (data-model §2).

    `axis_effect` — как доказательство влияет на смысловую ось (ослабляет/усиливает
    ось, а не другое доказательство). `relation_effect` — как доказательство
    относится к ДРУГОМУ доказательству (отменяет/изменяет его); требует `target_refs`
    (инвариант §116).
    """

    system: str
    signal_refs: tuple[str, ...]
    semantic_axis: str
    axis_effect: str | None
    strength: str
    explain_short: str
    relation_effect: str | None = None
    target_refs: tuple[str, ...] = ()
    domain_tags: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.system not in SYSTEMS:
            raise ValueError(f"system не из {sorted(SYSTEMS)}: {self.system!r}")
        if not self.signal_refs:
            raise ValueError("signal_refs пуст: доказательство без сигнала недопустимо")
        if self.axis_effect is not None and self.axis_effect not in AXIS_EFFECT:
            raise ValueError(f"axis_effect не из {sorted(AXIS_EFFECT)}: {self.axis_effect!r}")
        if self.relation_effect is not None and self.relation_effect not in RELATION_EFFECT:
            raise ValueError(
                f"relation_effect не из {sorted(RELATION_EFFECT)}: {self.relation_effect!r}"
            )
        if self.strength not in STRENGTH:
            raise ValueError(f"strength не из {sorted(STRENGTH)}: {self.strength!r}")
        # Инвариант data-model §116.
        if self.relation_effect is not None and not self.target_refs:
            raise ValueError("relation_effect задан, но target_refs пуст (§116)")


@dataclass(frozen=True, slots=True)
class Claim:
    """Одно показываемое утверждение о человеке (data-model §3).

    `proposition` — что утверждается (участвует в сравнении систем); `mechanism` —
    как устроено (в сравнении не участвует). `method_consensus` отделён от
    `confidence`: твёрдый внутри методики вывод может иначе считаться в другой школе.
    """

    system: str
    proposition: str
    claim_class: str
    valence: str
    evidence_refs: tuple[str, ...]
    confidence: Confidence
    salience: str
    mechanism: str = ""
    method_consensus: str = "established"
    internal_relations: dict[str, tuple[str, ...]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.system not in SYSTEMS:
            raise ValueError(f"system не из {sorted(SYSTEMS)}: {self.system!r}")
        if not self.proposition:
            raise ValueError("proposition пуст")
        if self.claim_class not in CLAIM_CLASS:
            raise ValueError(f"claim_class не из {sorted(CLAIM_CLASS)}: {self.claim_class!r}")
        if self.valence not in VALENCE:
            raise ValueError(f"valence не из {sorted(VALENCE)}: {self.valence!r}")
        if not self.evidence_refs:
            raise ValueError("evidence_refs пуст: claim без доказательств недопустим")
        if self.salience not in STRENGTH:
            raise ValueError(f"salience не из {sorted(STRENGTH)}: {self.salience!r}")
        if self.method_consensus not in CONSENSUS:
            raise ValueError(
                f"method_consensus не из {sorted(CONSENSUS)}: {self.method_consensus!r}"
            )
