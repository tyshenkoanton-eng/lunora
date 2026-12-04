"""Сторож контракта интерфейса (G17-S5-2): разбор элемента + инвентарь школы.

Эндпоинты обобщённые (без ПДн, без БД), поэтому проверяем синхронным TestClient.
Ключевое для «считаемости»: клик по элементу ВСЕГДА отвечает — текстом или честной
заглушкой; выдуманного текста нет; провенанс без дословных цитат; текст только русский.
"""

from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient

from lunora.api.app import app
from lunora.interpret.tables import BUCKETS, COVERAGES, SCHOOLS, load_table

client = TestClient(app)
LATIN = re.compile(r"[A-Za-z]")


def test_native_telemetry_disabled() -> None:
    """Нативная OTEL-телеметрия FastAPI выключена: при установленном otel-sdk она
    включается сама и падает на рассинхроне версий otel (get_logger). Регресс этого
    конфига снова уронит api-contract в CI — ловим детерминированно."""
    cfg = getattr(app, "_telemetry", None)
    assert cfg is not None, "нет app._telemetry — проверь версию FastAPI"
    assert cfg.get("tracing") is False
    assert cfg.get("metrics") is False
    assert cfg.get("logs") is False


def test_list_schools() -> None:
    r = client.get("/api/i/schools")
    assert r.status_code == 200
    body = r.json()
    assert sorted(body["schools"]) == sorted(SCHOOLS)
    assert set(body["available"]) <= set(SCHOOLS)
    # на текущем этапе таблицы есть у всех четырёх школ
    assert set(body["available"]) == set(SCHOOLS)


@pytest.mark.parametrize("school", SCHOOLS)
def test_school_inventory_matches_table(school: str) -> None:
    r = client.get(f"/api/i/school/{school}")
    assert r.status_code == 200
    body = r.json()
    table = load_table(school)
    assert body["available"] is True
    assert body["cells_total"] == len(table.cells)
    # покрытие суммируется в общее число
    assert body["coverage"]["ok"] + body["coverage"]["low_coverage"] == len(table.cells)
    # срезы складываются в общее число и не пустые
    assert sum(s["count"] for s in body["slices"]) == len(table.cells)
    assert body["slices"]


def test_unknown_school_404() -> None:
    assert client.get("/api/i/school/astro").status_code == 404
    assert client.get("/api/i/element/astro/foo.bar").status_code == 404


@pytest.mark.parametrize(
    "school,key",
    [
        ("western", "western.sun.1"),
        ("vedic", "vedic.bhava.sun.1"),
        ("bazi", "bazi.day_master.jia"),
        ("numerology", "numerology.number.1"),
    ],
)
def test_element_interpreted(school: str, key: str) -> None:
    r = client.get(f"/api/i/element/{school}/{key}")
    assert r.status_code == 200
    body = r.json()
    assert body["state"] == "interpreted"
    assert body["key"] == key
    assert body["text"] and body["text"].strip()
    assert not LATIN.search(body["text"]), "текст трактовки обязан быть только русским"
    assert body["coverage"] in COVERAGES
    # провенанс — только метаданные, без поля дословного текста
    for ref in body["references"]:
        assert ref["bucket"] in BUCKETS
        assert set(ref) == {"author", "source", "bucket"}


def test_element_not_interpreted_is_honest() -> None:
    # валидная школа, но такого ключа в таблице нет → честная заглушка, не выдумка
    r = client.get("/api/i/element/western/western.sun.999")
    assert r.status_code == 200
    body = r.json()
    assert body["state"] == "not_interpreted"
    assert body["text"] is None
    assert body["note"]
    assert not body["references"]


def test_element_matches_table_text() -> None:
    table = load_table("western")
    cell = table.cells[0]
    r = client.get(f"/api/i/element/western/{cell.key}")
    body = r.json()
    assert body["text"] == cell.text
    assert body["factor"] == cell.factor
    assert body["slice"] == cell.slice
