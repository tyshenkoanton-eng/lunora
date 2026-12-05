"""Подбор города — локальный поиск по снимку GeoNames (офлайн, без сети).

Раньше ходили в живой Nominatim (OSM): мусорные результаты и жёсткий лимит.
Теперь — `calc.places.search_places` по вендоренному снимку. Функция остаётся
async для совместимости с вызовом в роуте (сетевого ожидания внутри нет).
"""

from __future__ import annotations

from lunora.calc.places import search_places


async def geocode_city(query: str) -> list[dict]:
    return search_places(query)
