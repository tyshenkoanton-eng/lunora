"""Локальный подбор городов по вендоренному снимку GeoNames (офлайн, без сети).

Прежний геокодер ходил в живой Nominatim (OSM): без привязки к региону и без
ранжирования он на «Волг» отдавал мебельный магазин в Бразилии. Здесь — поиск по
снимку `data/vendor/geonames/cities5000.zip` (города и посёлки от 5000 жителей +
адм. центры, ~70 тыс.), ранжирование по населению, часовой пояс — из той же строки.

Отдельный снимок от `cities15000` (его использует `calc.timezone` для зоны по
ближайшему городу, S1) — здесь нужна бо́льшая полнота (сёла, малые города), а не
только города от 15 тыс. Русские названия — из `places_ru.tsv` (предпочтительные
имена из GeoNames alternatenames по РФ и странам бывшего СССР; см.
scripts/spike/build_places_ru.py).

Индекс: один раз строим отсортированный список ключей (имя/ascii/рус./кириллич.
альт-имена) → поиск по префиксу через bisect, затем ранжируем совпадения по
населению. Данные GeoNames — CC BY 4.0 (https://www.geonames.org/), атрибуция
обязательна.
"""

from __future__ import annotations

import bisect
import csv
import io
import pathlib
import zipfile
from functools import lru_cache

_VENDOR = pathlib.Path(__file__).resolve().parents[3] / "data" / "vendor" / "geonames"

_COLS = (
    "geonameid", "name", "asciiname", "alternatenames", "latitude", "longitude",
    "feature_class", "feature_code", "countrycode", "cc2", "admin1", "admin2",
    "admin3", "admin4", "population", "elevation", "dem", "timezone", "mod_date",
)

_COUNTRY_RU: dict[str, str] = {
    "RU": "Россия", "UA": "Украина", "BY": "Беларусь", "KZ": "Казахстан",
    "UZ": "Узбекистан", "TM": "Туркменистан", "TJ": "Таджикистан", "KG": "Киргизия",
    "AM": "Армения", "AZ": "Азербайджан", "GE": "Грузия", "MD": "Молдова",
    "LT": "Литва", "LV": "Латвия", "EE": "Эстония", "US": "США", "GB": "Великобритания",
    "DE": "Германия", "FR": "Франция", "IT": "Италия", "ES": "Испания", "PL": "Польша",
    "TR": "Турция", "CN": "Китай", "IN": "Индия", "IL": "Израиль", "CA": "Канада",
    "BR": "Бразилия", "PT": "Португалия", "CZ": "Чехия", "RS": "Сербия", "BG": "Болгария",
}

# Город: (отображаемое имя, страна, lat, lon, timezone, population).
_City = tuple[str, str, float, float, str, int]


def _is_cyrillic(s: str) -> bool:
    return any("Ѐ" <= ch <= "ӿ" for ch in s)


def _norm(s: str) -> str:
    """Нормализация ключа поиска: регистр + ё→е (люди набирают «е» вместо «ё»,
    напр. «Вешенская» должна находить «Вёшенскую»)."""
    return s.lower().replace("ё", "е")


@lru_cache(maxsize=1)
def _country_names() -> dict[str, str]:
    path = _VENDOR / "countryInfo.txt"
    if not path.exists():
        return {}
    out: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("#") or not line.strip():
            continue
        f = line.split("\t")
        if len(f) > 4 and f[0]:
            out[f[0]] = f[4]
    return out


@lru_cache(maxsize=1)
def _ru_names() -> dict[int, str]:
    path = _VENDOR / "places_ru.tsv"
    if not path.exists():
        return {}
    out: dict[int, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("#") or "\t" not in line:
            continue
        gid, name = line.split("\t", 1)
        try:
            out[int(gid)] = name.strip()
        except ValueError:
            continue
    return out


@lru_cache(maxsize=1)
def _index() -> tuple[list[_City], list[str], list[int]]:
    """Один раз: города + отсортированный список (ключ, индекс города) для bisect."""
    with zipfile.ZipFile(_VENDOR / "cities5000.zip") as zf:
        raw = zf.read("cities5000.txt").decode("utf-8")
    ru = _ru_names()
    country_en = _country_names()
    cities: list[_City] = []
    pairs: list[tuple[str, int]] = []  # (ключ поиска lower, индекс города)
    for row in csv.reader(io.StringIO(raw), delimiter="\t", quoting=csv.QUOTE_NONE):
        rec = dict(zip(_COLS, row, strict=True))
        gid = int(rec["geonameid"])
        display = ru.get(gid) or rec["name"]
        cc = rec["countrycode"]
        idx = len(cities)
        cities.append((
            display, _COUNTRY_RU.get(cc) or country_en.get(cc) or cc,
            float(rec["latitude"]), float(rec["longitude"]),
            rec["timezone"], int(rec["population"] or 0),
        ))
        alts = rec["alternatenames"].split(",") if rec["alternatenames"] else []
        keys = {_norm(rec["name"]), _norm(rec["asciiname"]), _norm(display)}
        keys.update(_norm(a) for a in alts if _is_cyrillic(a))
        for k in keys:
            if k:
                pairs.append((k, idx))
    pairs.sort()
    keys_sorted = [k for k, _ in pairs]
    idx_sorted = [i for _, i in pairs]
    return cities, keys_sorted, idx_sorted


def search_places(query: str, limit: int = 6) -> list[dict]:
    """Города по префиксу запроса, по населению сверху. Пусто при коротком запросе."""
    q = _norm(query.strip())
    if len(q) < 2:
        return []
    cities, keys, idxs = _index()
    lo = bisect.bisect_left(keys, q)
    seen_city: set[int] = set()
    matches: list[_City] = []
    i, n = lo, len(keys)
    while i < n and keys[i].startswith(q):
        ci = idxs[i]
        if ci not in seen_city:
            seen_city.add(ci)
            matches.append(cities[ci])
        i += 1
    matches.sort(key=lambda c: -c[5])  # по населению
    out: list[dict] = []
    seen_coord: set[tuple[float, float]] = set()
    for name, country, lat, lon, tz, _pop in matches:
        coord = (round(lat, 4), round(lon, 4))
        if coord in seen_coord:
            continue
        seen_coord.add(coord)
        out.append({
            "name": f"{name}, {country}" if country else name,
            "lat": lat, "lon": lon, "timezone": tz,
        })
        if len(out) >= limit:
            break
    return out


def nearest_place(lat: float, lon: float) -> dict | None:
    """Ближайший населённый пункт к точке (пин на карте). Отдаёт его имя, страну,
    часовой пояс и расстояние в км. Для расчёта фронт хранит точные координаты
    пользователя — этот ответ нужен лишь для подписи «рядом: …» и для пояса.

    Метрика — равнопромежуточная с поправкой cos φ (на малых расстояниях точна),
    этого достаточно: ближайший город на масштабах десятков км не перепутать.
    """
    import math

    cities, _keys, _idxs = _index()
    if not cities:
        return None
    coslat = math.cos(math.radians(lat))
    best: _City | None = None
    best_d2 = float("inf")
    for c in cities:
        dlat = c[2] - lat
        dlon = (c[3] - lon) * coslat
        d2 = dlat * dlat + dlon * dlon
        if d2 < best_d2:
            best_d2 = d2
            best = c
    if best is None:
        return None
    name, country, clat, clon, tz, _pop = best
    km = math.sqrt(best_d2) * 111.195  # dlat/dlon уже в градусах; 1° ≈ 111.195 км
    return {
        "name": name, "country": country, "lat": clat, "lon": clon,
        "timezone": tz, "distance_km": round(km, 1),
    }
