"""Контракт интерфейса: разбор элемента + инвентарь школы (G17-S5-2).

Читает обобщённые трактовки из `data/interpretations/<школа>.json` через
`interpret.tables` и отдаёт их фронту с fail-closed состоянием «считаемости»:
клик по элементу всегда отвечает — либо текстом, либо честной заглушкой
«ещё не разобрано». Персональные данные (градусы элемента) здесь не участвуют:
их фронт накладывает из `/api/chart`. Поэтому эндпоинты обобщённые, без ПДн и
без авторизации — как `/api/geocode`.

Отдельного движка не нужно: ключ ячейки (`western.sun.1`, `bazi.day_master.jia`)
приходит с чертежа, мы лишь ищем его в таблице школы.
"""

from __future__ import annotations

from collections import Counter

from fastapi import APIRouter, HTTPException

from lunora.api.schemas import (
    ElementResponse,
    ProvenanceRef,
    SchoolInventoryResponse,
    SchoolsResponse,
    SliceCount,
)
from lunora.interpret.tables import SCHOOLS, available_schools, load_table

router = APIRouter(prefix="/api/i")

_NOT_INTERPRETED_NOTE = (
    "Этот элемент посчитан, но мы его ещё не разобрали. Разбор добавим позже — "
    "выдумывать не станем."
)


def _check_school(school: str) -> None:
    if school not in SCHOOLS:
        raise HTTPException(
            404,
            {"error": "unknown_school", "message": f"нет школы «{school}»"},
        )


@router.get("/schools", response_model=SchoolsResponse)
def list_schools() -> SchoolsResponse:
    return SchoolsResponse(schools=list(SCHOOLS), available=list(available_schools()))


@router.get("/school/{school}", response_model=SchoolInventoryResponse)
def school_inventory(school: str) -> SchoolInventoryResponse:
    """Что в школе уже можно разобрать: число ячеек, покрытие, срезы."""
    _check_school(school)
    if school not in available_schools():
        return SchoolInventoryResponse(
            school=school, available=False, cells_total=0,
            coverage={"ok": 0, "low_coverage": 0}, slices=[],
        )
    table = load_table(school)
    cov = Counter(c.coverage for c in table.cells)
    slices = Counter(c.slice for c in table.cells)
    return SchoolInventoryResponse(
        school=school,
        available=True,
        cells_total=len(table.cells),
        coverage={"ok": cov.get("ok", 0), "low_coverage": cov.get("low_coverage", 0)},
        slices=[SliceCount(slice=s, count=n) for s, n in sorted(slices.items())],
    )


@router.get("/element/{school}/{key:path}", response_model=ElementResponse)
def element(school: str, key: str) -> ElementResponse:
    """Разбор одного элемента чертежа по ключу ячейки. Клик всегда отвечает:
    есть ячейка → текст; нет → честная заглушка (`not_interpreted`)."""
    _check_school(school)
    if school not in available_schools():
        return ElementResponse(
            school=school, key=key, state="not_interpreted", note=_NOT_INTERPRETED_NOTE
        )
    cell = load_table(school).by_key().get(key)
    if cell is None:
        return ElementResponse(
            school=school, key=key, state="not_interpreted", note=_NOT_INTERPRETED_NOTE
        )
    return ElementResponse(
        school=school,
        key=cell.key,
        state="interpreted",
        factor=cell.factor,
        slice=cell.slice,
        text=cell.text,
        tone=cell.tone,
        coverage=cell.coverage,
        status=cell.status,
        references=[
            ProvenanceRef(author=r.author, source=r.source, bucket=r.bucket)
            for r in cell.references
        ],
    )
