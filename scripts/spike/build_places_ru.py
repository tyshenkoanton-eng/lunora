#!/usr/bin/env python3
"""build_places_ru — предпочтительные русские имена городов из GeoNames alternatenames.

Вход (НЕ коммитим — качаем разово): per-country файлы
  https://download.geonames.org/export/dump/alternatenames/<CC>.zip
для РФ и стран бывшего СССР. Берём строки isolanguage=ru, отбрасываем
исторические/разговорные, предпочитаем isPreferredName, иначе самое короткое имя;
ограничиваемся geonameid из вендоренного снимка cities5000.

Выход (коммитим): data/vendor/geonames/places_ru.tsv  (geonameid<TAB>русское имя).
Данные GeoNames — CC BY 4.0 (https://www.geonames.org/), атрибуция обязательна.

Запуск:
  cd /tmp && mkdir geo && cd geo
  for cc in RU UA BY KZ UZ TM TJ KG AM AZ GE MD LT LV EE; do \
    curl -fsSLO "https://download.geonames.org/export/dump/alternatenames/$cc.zip"; \
    unzip -o -q "$cc.zip"; done
  PYTHONPATH=<repo>/scripts/spike python3 <repo>/scripts/spike/build_places_ru.py /tmp/geo
"""
from __future__ import annotations

import csv
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import geonames_vendor as gv  # noqa: E402

_SNAPSHOT = "cities5000"

_COLS = ["alternateNameId", "geonameid", "isolanguage", "alt", "isPreferredName",
         "isShortName", "isColloquial", "isHistoric", "from", "to"]


def build(alt_dir: pathlib.Path, out: pathlib.Path) -> int:
    city_ids = set(gv.load_cities(name=_SNAPSHOT).keys())
    cand: dict[int, list[tuple[bool, bool, bool, str]]] = {}
    for f in sorted(alt_dir.glob("*.txt")):
        if f.name == "readme.txt":
            continue
        with open(f, encoding="utf-8") as fh:
            for row in csv.reader(fh, delimiter="\t", quoting=csv.QUOTE_NONE):
                if len(row) < 8:
                    continue
                d = dict(zip(_COLS, row + [""] * (10 - len(row)), strict=False))
                if d["isolanguage"] != "ru":
                    continue
                try:
                    gid = int(d["geonameid"])
                except ValueError:
                    continue
                if gid not in city_ids or not d["alt"].strip():
                    continue
                cand.setdefault(gid, []).append((
                    d["isPreferredName"] == "1", d["isColloquial"] == "1",
                    d["isHistoric"] == "1", d["alt"].strip()))

    def pick(lst: list[tuple[bool, bool, bool, str]]) -> str:
        good = [x for x in lst if not x[1] and not x[2]]  # не разговорное/историческое
        pool = good or lst
        pool.sort(key=lambda x: (not x[0], len(x[3])))  # предпочтительное, затем короче
        return pool[0][3]

    names = {gid: pick(lst) for gid, lst in cand.items()}
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("# geonameid\tru_name — предпочтительные русские имена городов (cities5000)\n")
        fh.write("# Источник: GeoNames alternatenames (РФ + бывший СССР), CC BY 4.0, "
                 "https://www.geonames.org/\n")
        for gid in sorted(names):
            fh.write(f"{gid}\t{names[gid]}\n")
    return len(names)


if __name__ == "__main__":
    alt = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/geo")
    dest = pathlib.Path(__file__).resolve().parents[2] / "data/vendor/geonames/places_ru.tsv"
    n = build(alt, dest)
    print(f"{n} городов → {dest}")
