"""Локальный подбор городов (calc.places) по снимку GeoNames cities5000 — офлайн.

Проверяем то, из-за чего заводили базу: «Волг» даёт Волгоград (а не мебельный
магазин в Бразилии), ранжирование по населению, русские имена, часовой пояс в
ответе, поиск и латиницей и кириллицей, покрытие малых городов.
"""

import asyncio

from lunora.calc.geocode import geocode_city
from lunora.calc.places import nearest_place, search_places


def test_volg_ranks_volgograd_first():
    r = search_places("Волг")
    assert r, "по «Волг» должны быть результаты"
    assert r[0]["name"].startswith("Волгоград")
    assert r[0]["timezone"] == "Europe/Volgograd"
    # никакой бразильской мебели/португальских водопадов в топе
    assert "Бразилия" not in r[0]["name"]


def test_latin_query_finds_russian_city():
    r = search_places("Volgograd")
    assert r and r[0]["name"].startswith("Волгоград")


def test_results_are_population_ranked():
    r = search_places("Моск")
    assert r and r[0]["name"].startswith("Москва")  # крупнейший — первым


def test_small_town_is_covered():
    # Тахтамукай (~5 тыс.) — пример реального места рождения, был пустой в cities15000
    r = search_places("Тахтамук")
    assert any(x["name"].startswith("Тахтамукай") for x in r)


def test_every_result_has_timezone_and_coords():
    for x in search_places("Казан"):
        assert x["timezone"]
        assert isinstance(x["lat"], float) and isinstance(x["lon"], float)


def test_short_query_returns_empty():
    assert search_places("a") == []
    assert search_places(" ") == []


def test_limit_respected_and_coords_deduped():
    r = search_places("Сан", limit=5)
    assert len(r) <= 5
    coords = [(round(x["lat"], 4), round(x["lon"], 4)) for x in r]
    assert len(coords) == len(set(coords))


def test_ex_ussr_capitals_in_russian():
    for q, city in [("Минск", "Минск"), ("Алмат", "Алматы"), ("Киев", "Киев")]:
        r = search_places(q)
        assert r and r[0]["name"].startswith(city), (q, r[:1])


def test_yo_normalized_both_ways():
    # люди набирают «е» вместо «ё» — «Вешенская» должна находить «Вёшенскую»,
    # и наоборот; в выдаче имя остаётся с «ё»
    for q in ("Вешенская", "Вёшенская"):
        r = search_places(q)
        assert r and r[0]["name"].startswith("Вёшенская"), (q, r[:1])
    assert search_places("Орел")[0]["name"].startswith("Орёл")


def test_geocode_city_wrapper_matches():
    assert asyncio.run(geocode_city("Волг")) == search_places("Волг")


# ── Реверс по точке карты (пин → ближайший город + пояс) ───────────────────────


def test_nearest_place_returns_city_and_zone():
    # точка в Москве → Москва, доли км, Europe/Moscow
    p = nearest_place(55.7522, 37.6156)
    assert p and p["name"] == "Москва" and p["timezone"] == "Europe/Moscow"
    assert p["distance_km"] < 2


def test_nearest_place_for_small_point_gives_nearby_town_and_right_zone():
    # глухая точка под Волгоградом → ближайший город в зоне Волгограда
    p = nearest_place(48.5, 44.6)
    assert p and p["timezone"] == "Europe/Volgograd"
    assert p["distance_km"] < 60  # город действительно рядом, не за сотни км


def test_nearest_place_distance_is_sane():
    # координаты самого города → расстояние почти ноль
    p = nearest_place(55.7522, 37.6156)
    assert 0 <= p["distance_km"] < 1
