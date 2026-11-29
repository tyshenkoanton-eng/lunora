"""Минимальный контракт результата движка (G17-S2, решение Антона №5).

Одна величина движка — `Result`:
  - `value` — посчитанное значение (без округления для отображения), либо `None`;
  - `rule` — идентификатор правила спеки и его версия (semver; `0.x` до подписи практика,
    ENGINE-SPEC §1.3);
  - `stability` — тег ARCHITECTURE §4.5 (`stable` / `range` / `undetermined`) или
    `convention`, если значение зависит от выбора метода;
  - `not_computed` — причина из ENGINE-SPEC §1.2, если величина не считается. Тогда
    `value is None`: частичный результат под видом полного не выдаётся (fail closed).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

NOT_COMPUTED_REASONS = frozenset(
    {
        "no_birth_time",
        "no_place",
        "no_sex",
        "no_name",
        "no_vowels",
        "no_consonants",
        "name_not_supported",
        "not_applicable_latitude",
        "rule_not_formalized",
        "out_of_v1",
        "table_not_verified",
        # §1.4 детерминизм (ревью S4-2 B-01): «сегодня» приходит параметром, не из часов;
        # без даты расчёта активная даша/период не считается (сама последовательность — да).
        "no_as_of_date",
    }
)
STABILITY_TAGS = frozenset({"stable", "range", "undetermined", "convention"})
# Методологический статус правила (ревью S4-2, B-03): canonical — прямо из цитируемого источника;
# authorial — формализованное правило Луноры (пороги) на основе источника; experimental —
# неподтверждённый авторский свод, голосовать НЕЛЬЗЯ до подписи практика.
METHOD_STATUSES = frozenset({"canonical", "authorial", "experimental"})
_SEMVER = re.compile(r"^\d+\.\d+\.\d+$")


@dataclass(frozen=True, slots=True)
class Rule:
    """Правило расчёта: ID из спеки и его версия (semver)."""

    id: str
    version: str

    def __post_init__(self) -> None:
        if not self.id:
            raise ValueError("rule id пуст")
        if not _SEMVER.match(self.version):
            raise ValueError(f"версия правила не semver: {self.version!r}")


@dataclass(frozen=True, slots=True)
class Result:
    """Одна величина движка: значение по правилу либо `not_computed` с причиной."""

    rule: Rule
    value: Any = None
    stability: str = "stable"
    not_computed: str | None = None
    # допуск к голосованию в консенсусе (ревью S4-2, B-03): типизирован, не текстом в note.
    can_vote: bool = True
    method_status: str = "canonical"
    detail: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.stability not in STABILITY_TAGS:
            raise ValueError(f"неизвестный тег stability: {self.stability!r}")
        if self.method_status not in METHOD_STATUSES:
            raise ValueError(f"неизвестный method_status: {self.method_status!r}")
        if self.not_computed is not None:
            if self.not_computed not in NOT_COMPUTED_REASONS:
                raise ValueError(f"неизвестная причина not_computed: {self.not_computed!r}")
            if self.value is not None:
                raise ValueError("у not_computed не может быть значения")
        # M-10: запрещаем «пустое посчитанное» — value None без причины not_computed.
        elif self.value is None:
            raise ValueError(
                f"Result({self.rule.id}) без значения и без not_computed (M-10): "
                "задайте value или оформите через missing(rule, reason)"
            )
        # B-03: неподтверждённое правило или непосчитанная величина голосовать не могут.
        if self.can_vote and self.method_status == "experimental":
            raise ValueError(
                f"Result({self.rule.id}): experimental-правило не может голосовать (B-03)"
            )
        if self.can_vote and self.not_computed is not None:
            raise ValueError(f"Result({self.rule.id}): not_computed не может голосовать")

    @classmethod
    def computed(
        cls, rule: Rule, value: Any, *, stability: str = "stable",
        method_status: str = "canonical", can_vote: bool | None = None, **detail: Any
    ) -> Result:
        # F09: computed(None) запрещён — частичный результат под видом посчитанного.
        # Непосчитанная величина оформляется только через `missing(...)` с причиной.
        if value is None:
            raise ValueError(
                f"Result.computed({rule.id}) со значением None запрещён (F09): "
                "используйте Result.missing(rule, reason)"
            )
        # дефолт допуска к голосованию: experimental — никогда, прочие — да (если не задано явно).
        if can_vote is None:
            can_vote = method_status != "experimental"
        return cls(rule=rule, value=value, stability=stability, method_status=method_status,
                   can_vote=can_vote, detail=dict(detail))

    @classmethod
    def missing(cls, rule: Rule, reason: str, **detail: Any) -> Result:
        return cls(rule=rule, not_computed=reason, can_vote=False, detail=dict(detail))

    @property
    def is_computed(self) -> bool:
        return self.not_computed is None
