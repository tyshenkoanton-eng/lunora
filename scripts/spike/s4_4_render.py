"""S4-4d: сквозной прогон живого разбора.

BirthData → calculate (движки S4-2) → resolve_keys → build_plan → render_document (LLM).

Полные данные (включая имя/пол) идут в ДВИЖКИ/КАРТУ (нужны нумерологии и конвенциям).
В LLM-пакет имя/пол НЕ попадают по конструкции (пакет собирается из обобщённых
факторов и текстов ячеек) — страж `llm/pii.py` держит это fail-closed.

Пример:
  python scripts/spike/s4_4_render.py \
      --date 1990-05-15 --time 14:30 --precision exact \
      --lat 55.75 --lon 37.62 --tz Europe/Moscow --sex m \
      --surname Иванов --given Иван --patronymic Иванович

  --dry   — не вызывать модель: напечатать план и пакет (проверка без сети).
"""

from __future__ import annotations

import argparse
import asyncio
from datetime import UTC, date, datetime, time

from lunora.calc.engine import calculate
from lunora.calc.serialize import chart_to_dict
from lunora.calc.types import BirthData, BirthTimePrecision
from lunora.engines.numerology import FullName
from lunora.interpret.narrative import build_document_package, build_plan, render_document


def _chart_dict(data: BirthData) -> dict:
    full = calculate(data, as_of_date=datetime.now(UTC).date())
    return {
        "western": chart_to_dict(full.western),
        "vedic": chart_to_dict(full.vedic),
        "chinese": chart_to_dict(full.chinese),
        "numerology": chart_to_dict(full.numerology),
    }


_SCHOOL_RU = {"western": "Западная", "vedic": "Ведическая",
              "bazi": "Ба-Цзы", "numerology": "Нумерология"}


def _print_plan(plan, full: bool = False) -> None:
    print("=" * 70)
    print(f"ПЛАН РАЗБОРА · систем: {len(plan.schools_present)} · "
          f"тем: {len(plan.themes)} · факторов: {len(plan.items)}")
    print("=" * 70)
    print("\n— ЧАСТЬ А. ТЕМЫ (Трактовка Луноры → Источники → голоса школ) —")
    for tb in plan.themes:
        print(f"\n### {tb.title} — {tb.subtitle}   ({tb.agreement_label})")
        print(f"  Трактовка Луноры: ведущая фраза · «{tb.th1}» · «Что мешает»")
        print("  — Источники —")
        for school, s_items in tb.by_school:
            flag = " [один голос]" if any(i.coverage == "low_coverage" for i in s_items) else ""
            print(f"  [{_SCHOOL_RU[school]}]{flag}")
            if full:
                for it in s_items:
                    print(f"    {it.text}")
        for name in tb.silent:
            print(f"  {name} — молчит. В этой системе нет инструмента для расчёта такой темы.")

    print("\n\n— ЧАСТЬ Б. КАК ЭТО ПОСЧИТАНО (чертежи школ + опоры) —")
    for school, art in plan.artifacts:
        print(f"\n  [{_SCHOOL_RU[school]}] — чертёж:")
        for ln in art:
            print(f"    {ln}")


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("--date", required=True, help="YYYY-MM-DD")
    p.add_argument("--time", default="12:00", help="HH:MM")
    p.add_argument("--precision", default="exact",
                   choices=[e.value for e in BirthTimePrecision])
    p.add_argument("--lat", type=float, required=True)
    p.add_argument("--lon", type=float, required=True)
    p.add_argument("--tz", required=True, help="IANA, напр. Europe/Moscow")
    p.add_argument("--sex", choices=["m", "f"], required=True)
    p.add_argument("--surname", default="Тест")
    p.add_argument("--given", default="Тест")
    p.add_argument("--patronymic", default=None)
    p.add_argument("--dry", action="store_true", help="не звать модель — печать плана и пакета")
    p.add_argument("--full-plan", action="store_true",
                   help="печать плана с полными текстами ячеек")
    return p.parse_args()


async def _main() -> None:
    a = _parse_args()
    y, m, d = (int(x) for x in a.date.split("-"))
    hh, mm = (int(x) for x in a.time.split(":"))
    data = BirthData(
        birth_date=date(y, m, d), birth_time=time(hh, mm),
        precision=BirthTimePrecision(a.precision),
        lat=a.lat, lon=a.lon, timezone=a.tz, sex=a.sex,
        full_name=FullName(surname=a.surname, given=a.given, patronymic=a.patronymic),
        name=a.given,
    )
    plan = build_plan(_chart_dict(data))
    _print_plan(plan, full=a.full_plan)

    if a.full_plan:
        return
    if a.dry:
        print("\n" + "=" * 70 + "\nПАКЕТ ДЛЯ МОДЕЛИ (dry)\n" + "=" * 70)
        for msg in build_document_package(plan):
            print(f"\n--- role: {msg['role']} ---\n{msg['content']}")
        return

    print("\n" + "=" * 70 + "\nЖИВОЙ РАЗБОР (модель документа)\n" + "=" * 70 + "\n")
    print(await render_document(plan))


if __name__ == "__main__":
    asyncio.run(_main())
