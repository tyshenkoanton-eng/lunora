"""G17-S4-2g №4 (манифест §6.2): реестр реализованных ID правил движков — сторож дрейфа.

Ревью (архитектурный отчёт): «реализованные ID ⊆ заявленные в §6.2» — без сторожа новый или
удалённый сигнал проходит незамеченным, и спека расходится с кодом. Здесь — явный пин всего
множества `rule.id`, которые эмитят четыре движка (на эталонном входе + без времени, чтобы
поймать и not_computed-ID). Любое добавление/удаление сигнала обязано осознанно обновить реестр
и спеку §6.2. 152-ФЗ: во входе только место/дата/время/координаты и тестовое ФИО.
"""

from datetime import date, time

from lunora.engines import bazi as bz
from lunora.engines import numerology as num
from lunora.engines import vedic as vd
from lunora.engines import western as we
from lunora.engines.numerology import FullName
from lunora.timeplace.resolve import resolve

FN = FullName("Куликов", "Роман", "Николаевич")
LAT, LON, TZ = 55.7558, 37.6173, "Europe/Moscow"
BD = date(1990, 3, 15)
AS_OF = date(2026, 1, 1)

# Реестр реализованных ID правил (§6.2). Группировка по школе. Новый сигнал → добавить сюда
# И в ENGINE-SPEC §6.2; удалённый → убрать из обоих. Сторож падает при любом расхождении.
WESTERN = {
    "w.position", "w.angle.asc", "w.angle.mc", "w.house.cusp", "w.aspect",
    "w.sect", "w.dignity.essential_own",
}
VEDIC = {"v.rashi", "v.dignity", "v.yoga", "v.dasha.vimshottari"}
BAZI = {
    "bz.pillar.year", "bz.pillar.month", "bz.pillar.day", "bz.pillar.hour",
    "bz.hidden_stems", "bz.month_command", "bz.ten_gods", "bz.dayun",
    "bz.elements.count8", "bz.elements.weighted", "bz.elements.hidden_only",
    "bz.dm.season", "bz.dm.roots", "bz.dm.support", "bz.dm.class",
}
NUMEROLOGY = {
    "num.life_path", "num.birthday", "num.expression", "num.heart", "num.persona",
    "num.maturity", "num.karmic_debt_check", "num.pinnacle_1", "num.pinnacle_2",
    "num.pinnacle_3", "num.pinnacle_4", "num.challenge_1", "num.challenge_2",
    "num.challenge_3", "num.challenge_4", "num.periods", "num.transitions",
    "num.psychomatrix", "num.cells", "num.lines", "num.levels", "num.work",
    "num.influence", "num.potentials",
}
MANIFEST = WESTERN | VEDIC | BAZI | NUMEROLOGY


def _emitted() -> set[str]:
    ids: set[str] = set()
    m = resolve(BD, time(14, 30), TZ)
    for r in we.signals(we.chart(m, LAT, LON)):
        ids.add(r.rule.id)
    for r in vd.signals(vd.chart(m, LAT, LON, now=AS_OF)):
        ids.add(r.rule.id)
    for r in bz.signals(bz.chart(m, LAT, LON, sex="m")):
        ids.add(r.rule.id)
    for r in num.signals(num.calculate(birth_date=BD, name_birth=FN)):
        ids.add(r.rule.id)
    # без времени — ловит ID, что появляются только как not_computed
    mnt = resolve(BD, None, TZ)
    for r in we.signals(we.chart(mnt, LAT, LON)):
        ids.add(r.rule.id)
    for r in vd.signals(vd.chart(mnt, LAT, LON)):
        ids.add(r.rule.id)
    for r in bz.signals(bz.chart(mnt, LAT, LON, sex="m")):
        ids.add(r.rule.id)
    return ids


def test_emitted_rule_ids_match_manifest():
    emitted = _emitted()
    new = emitted - MANIFEST
    gone = MANIFEST - emitted
    assert not new, f"новые ID правил без записи в реестре §6.2: {sorted(new)}"
    assert not gone, f"ID из реестра §6.2 больше не эмитятся движками: {sorted(gone)}"


def test_every_id_belongs_to_a_known_school():
    prefixes = {"w.", "v.", "bz.", "num."}
    assert all(any(i.startswith(p) for p in prefixes) for i in MANIFEST)
