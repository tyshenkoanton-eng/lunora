"""Западный движок (ENGINE-SPEC §2.4–2.6, §3.1, §3.7, G17-S2c).

Сборка карты поверх эфемеридного слоя (`_ephem`, доказан в S1): знаки и градусы тел, дома по
цельным знакам и по Плацидусу (на полярных широтах — `not_applicable_latitude`), лунные узлы,
аспекты пяти птолемеевых видов по орбисам §3.7 (меньший ряд Лилли).

Scope S2c — расчёт и регрессия ошибок прототипа (пропуск Солнца; высшие планеты — сигнал по
дому и аспектам, не по знаку). S4-2a добавил секту (§3.2) и эссенциальный балл по Лилли
(§3.4, `w.dignity.essential_own`). Акцидентальные достоинства, Жребий, профекции, фирдария,
диспозиторы, альмутен, сожжение — по-прежнему S4 (`known_gap`).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import UTC, datetime

from lunora.calc import _ephem as eph
from lunora.engines.result import Result, Rule
from lunora.engines.western_dignity import CLASSICAL, essential_own
from lunora.timeplace.resolve import ResolvedMoment

RULES_VERSION = "0.1.0"  # 0.x — до подписи практика (ENGINE-SPEC §1.3)

SIGNS = (
    "Овен", "Телец", "Близнецы", "Рак", "Лев", "Дева",
    "Весы", "Скорпион", "Стрелец", "Козерог", "Водолей", "Рыбы",
)
# порядок септенера + высшие; имена ядра (_ephem) → русские
_BODY_NAMES: tuple[tuple[str, str], ...] = (
    ("sun", "Солнце"), ("moon", "Луна"), ("mercury", "Меркурий"), ("venus", "Венера"),
    ("mars", "Марс"), ("jupiter", "Юпитер"), ("saturn", "Сатурн"),
    ("uranus", "Уран"), ("neptune", "Нептун"), ("pluto", "Плутон"),
)
SEPTENER = frozenset({"Солнце", "Луна", "Меркурий", "Венера", "Марс", "Юпитер", "Сатурн"})
OUTER = ("Уран", "Нептун", "Плутон")

# §3.7 полные орбисы (меньший ряд Лилли)
ORB = {
    "Солнце": 15.0, "Луна": 12.0, "Меркурий": 7.0, "Венера": 7.0, "Марс": 7.0,
    "Юпитер": 9.0, "Сатурн": 9.0, "Уран": 5.0, "Нептун": 5.0, "Плутон": 5.0,
}
ASPECTS: tuple[tuple[str, float, str], ...] = (
    ("соединение", 0.0, "нейтральный"),
    ("секстиль", 60.0, "гармоничный"),
    ("квадратура", 90.0, "напряжённый"),
    ("трин", 120.0, "гармоничный"),
    ("оппозиция", 180.0, "напряжённый"),
)
PARTILE_ORB = 1.0  # аспект партильный, если точен до 1° (§3.7, draft)
# M6: шаг для мгновенного направления аспекта (1 мин в сутках) — мал, чтобы не перескочить
# точную точку даже для Луны (~0,009° за 1 мин), и достаточен по точности float для знака.
_APPLY_STEP_DAYS = 1.0 / 1440.0


def _rule(name: str) -> Rule:
    return Rule(f"w.{name}", RULES_VERSION)


def sign_index(lon: float) -> int:
    """Индекс знака 0…11; интервалы полуоткрыты `[k·30, (k+1)·30)` (§1.4)."""
    return math.floor((lon % 360.0) / 30.0)


def sign_name(lon: float) -> str:
    return SIGNS[sign_index(lon)]


def separation(a: float, b: float) -> float:
    return abs(((a - b + 180.0) % 360.0) - 180.0)


@dataclass(frozen=True, slots=True)
class PlanetView:
    name: str
    longitude: float
    speed: float
    sign: str
    degree_in_sign: float
    retrograde: bool
    house_whole: int | None = None
    house_placidus: int | None = None


@dataclass(frozen=True, slots=True)
class AspectView:
    a: str
    b: str
    type: str
    nature: str
    angle: float
    orb: float
    applying: bool
    partile: bool
    out_of_sign: bool


@dataclass(frozen=True)
class WesternChart:
    planets: dict[str, PlanetView]
    aspects: tuple[AspectView, ...]
    asc: float | None
    mc: float | None
    placidus: tuple[float, ...] | None
    placidus_not_computed: str | None
    has_time: bool
    stability: str = "stable"
    # §3.2 — секта: "дневная"/"ночная" при наличии времени, иначе None (no_birth_time).
    sect: str | None = None
    # "range", если в пределах допуска времени Солнце пересекает горизонт (GW-06), иначе "stable".
    sect_stability: str = "stable"


def _primary_hypothesis(moment: ResolvedMoment):
    return next((h for h in moment.hypotheses if h.weight == "primary"), moment.hypotheses[0])


def _primary_instant(moment: ResolvedMoment):
    return eph.instant(_primary_hypothesis(moment).utc_start.astimezone(UTC))


def _sect(sun_lon: float, asc: float) -> str:
    """§3.2: дневная ⇔ (λ☉ − ASC) mod 360° > 180° (Солнце над горизонтом, дуга DC→MC→ASC)."""
    return "дневная" if (sun_lon - asc) % 360.0 > 180.0 else "ночная"


def sect_at(dt: datetime, lat: float, lon: float) -> str:
    """Секта (§3.2) на мгновение `dt` — сигнал устойчивости §4.5. Зависит от Солнца и ASC,
    поэтому у горизонта (и на высоких широтах с быстрым асцендентом) может смениться в пределах
    допуска времени — тогда `w.sect` помечается `range` общим механизмом, как и всё остальное."""
    t = eph.instant(dt if dt.tzinfo else dt.replace(tzinfo=UTC))
    return _sect(eph.body(t, "sun").lon, eph.angles(t, lat, lon).asc)


def _find_house(lon: float, cusps: tuple[float, ...]) -> int:
    for i in range(12):
        a, b = cusps[i], cusps[(i + 1) % 12]
        inside = (a <= lon < b) if a < b else (lon >= a or lon < b)
        if inside:
            return i + 1
    return 1


def _aspects(planets: dict[str, PlanetView]) -> tuple[AspectView, ...]:
    # порядок внутри пары — по порядку планет (септенер, затем высшие), как в golden-эталоне
    order = [ru for _, ru in _BODY_NAMES]
    names = [n for n in order if n in planets]
    out: list[AspectView] = []
    for i, x in enumerate(names):
        for y in names[i + 1:]:
            px, py = planets[x], planets[y]
            sep = separation(px.longitude, py.longitude)
            limit = (ORB[x] + ORB[y]) / 2.0
            for name, angle, nature in ASPECTS:
                orb = abs(sep - angle)
                if orb <= limit:
                    # M6: сходящийся/расходящийся — по МГНОВЕННОМУ направлению орба. Прежний шаг
                    # 0,5 суток (12 ч) мог перескочить точную точку (Луна ~6,5° за 12 ч) и
                    # перепутать направление. Малый шаг (1 мин) даёт производную без перескока.
                    sep_next = separation(px.longitude + px.speed * _APPLY_STEP_DAYS,
                                          py.longitude + py.speed * _APPLY_STEP_DAYS)
                    applying = bool(abs(sep_next - angle) < orb)
                    # «через знак» (§3.7): фактическое расстояние в знаках ≠ углу / 30 (α/30
                    # знаков — «в знаке»: трин = 4 знака, секстиль = 2 и т.д.; соединение = 0)
                    sign_sep = (sign_index(px.longitude) - sign_index(py.longitude)) % 12
                    sign_sep = min(sign_sep, 12 - sign_sep)
                    out.append(AspectView(
                        a=x, b=y, type=name, nature=nature, angle=angle, orb=round(orb, 4),
                        applying=applying, partile=orb <= PARTILE_ORB,
                        out_of_sign=sign_sep != round(angle / 30.0),
                    ))
                    break
    return tuple(out)


def aspect_keys_at(dt: datetime, lat: float, lon: float) -> frozenset[tuple[str, str, str]]:
    """Ключи аспектов (a, b, type) на мгновение `dt` — сигнал устойчивости §4.5. Аспекты
    зависят только от эклиптических долгот (не от ASC/места; lat/lon — ради единой сигнатуры
    сигнала). У границы орба быстрое тело (Луна) может образовать/разорвать аспект в пределах
    допуска времени — такой аспект помечается `range`."""
    t = eph.instant(dt if dt.tzinfo else dt.replace(tzinfo=UTC))
    planets: dict[str, PlanetView] = {}
    for key, ru in _BODY_NAMES:
        bp = eph.body(t, key)
        planets[ru] = PlanetView(
            name=ru, longitude=bp.lon, speed=bp.speed, sign=sign_name(bp.lon),
            degree_in_sign=round(bp.lon % 30.0, 4), retrograde=bp.retrograde,
        )
    return frozenset((a.a, a.b, a.type) for a in _aspects(planets))


def chart(moment: ResolvedMoment, lat: float, lon: float) -> WesternChart:
    """Западная карта на момент рождения; `lat`, `lon` — геодезические градусы (WGS-84)."""
    t = _primary_instant(moment)
    has_time = moment.local_time is not None

    asc = mc = None
    placidus = None
    placidus_nc = None
    if has_time:
        ang = eph.angles(t, lat, lon)
        asc, mc = ang.asc, ang.mc
        pl = eph.placidus(ang.ramc, lat, ang.obliquity)
        if isinstance(pl, eph.NotComputed):
            placidus_nc = pl.reason
        else:
            placidus = pl

    planets: dict[str, PlanetView] = {}
    for key, ru in _BODY_NAMES:
        bp = eph.body(t, key)
        hw = eph.whole_sign_house(bp.lon, asc) if asc is not None else None
        hp = _find_house(bp.lon, placidus) if placidus is not None else None
        planets[ru] = PlanetView(
            name=ru, longitude=bp.lon, speed=bp.speed, sign=sign_name(bp.lon),
            degree_in_sign=round(bp.lon % 30.0, 4), retrograde=bp.retrograde,
            house_whole=hw, house_placidus=hp,
        )
    # §2.6/Р-9: в западной — истинные узлы
    node = eph.true_node(t)
    for nm, nlon in (("Раху", node), ("Кету", eph.south_node(node))):
        hw = eph.whole_sign_house(nlon, asc) if asc is not None else None
        hp = _find_house(nlon, placidus) if placidus is not None else None
        planets[nm] = PlanetView(
            name=nm, longitude=nlon, speed=0.0, sign=sign_name(nlon),
            degree_in_sign=round(nlon % 30.0, 4), retrograde=False,
            house_whole=hw, house_placidus=hp,
        )

    # §3.2 — секта по Солнцу и ASC карты (тот же инстант, что asc/Солнце: начало окна).
    sect = None
    sect_stability = "stable"
    if has_time and asc is not None:
        sect = _sect(planets["Солнце"].longitude, asc)
        hyp = _primary_hypothesis(moment)
        if hyp.utc_end != hyp.utc_start:  # ненулевой допуск времени — проверяем другой край окна
            t_end = eph.instant(hyp.utc_end.astimezone(UTC))
            asc_end = eph.angles(t_end, lat, lon).asc
            if _sect(eph.body(t_end, "sun").lon, asc_end) != sect:
                sect_stability = "range"  # GW-06: горизонт пересечён внутри допуска

    planet_only = {k: v for k, v in planets.items() if k not in ("Раху", "Кету")}
    return WesternChart(
        planets=planets, aspects=_aspects(planet_only), asc=asc, mc=mc,
        placidus=placidus, placidus_not_computed=placidus_nc, has_time=has_time,
        sect=sect, sect_stability=sect_stability,
    )


def has_sun(chart: WesternChart) -> bool:
    """Инвариант §04_product: Солнце присутствует во всех наборах с септенером."""
    return "Солнце" in chart.planets and set(chart.planets) >= SEPTENER


def outer_signal(chart: WesternChart, planet: str) -> dict:
    """Высшая планета: сигнал по дому и аспектам к личным планетам, НЕ по знаку (§04_product)."""
    pv = chart.planets[planet]
    aspects = [a for a in chart.aspects if planet in (a.a, a.b)]
    personal = {"Солнце", "Луна", "Меркурий", "Венера", "Марс"}
    to_personal = sorted(
        (a.b if a.a == planet else a.a, a.type)
        for a in aspects
        if (a.b if a.a == planet else a.a) in personal
    )
    return {"house": pv.house_whole, "aspects_to_personal": to_personal}


def snapshot(chart: WesternChart) -> dict:
    """Плоский снимок карты по путям golden-кейсов."""
    out: dict = {}
    for name, pv in chart.planets.items():
        out[f"planets.{name}.sign"] = pv.sign
        out[f"planets.{name}.house_whole"] = pv.house_whole
        out[f"planets.{name}.house_placidus"] = pv.house_placidus
    out["aspects.count"] = len(chart.aspects)
    for a in chart.aspects:
        out[f"aspects.{a.a}|{a.b}.type"] = a.type
        out[f"aspects.{a.a}|{a.b}.orb"] = a.orb
    if chart.placidus_not_computed:
        out["placidus.not_computed"] = chart.placidus_not_computed
    out["houses_whole.count"] = sum(
        1 for pv in chart.planets.values() if pv.house_whole is not None
    ) and 12 if chart.has_time else 0
    return out


@dataclass(frozen=True)
class _Signals:
    chart: WesternChart
    rows: list[Result] = field(default_factory=list)


def _dignity_row(name: str, pv: PlanetView, chart: WesternChart) -> Result:
    """Эссенциальный балл планеты как сигнал `w.dignity.essential_own` (§3.4).

    Триплицитет зависит от секты. Если секта известна и стабильна — один балл. Если секта
    неизвестна (нет времени) или `range` (у горизонта) — считаем оба варианта: при равенстве
    баллов — `stable` (неопределённость секты на результат не влияет), при расхождении —
    `range` c обоими значениями (§8.4; §134 «балл целиком становится range»).
    """
    if chart.sect is not None and chart.sect_stability == "stable":
        candidates = (chart.sect == "дневная",)
    else:
        candidates = (True, False)
    # M5: достоинства (терм/фас) решаются по ГРАНИЦАМ градусов — передаём полную точность
    # долготы, а не округлённый для показа degree_in_sign (5,99996° → round → 6,0000° сменил
    # бы терм). Округление — только в отображении.
    full_degree = pv.longitude % 30.0
    scored = {is_day: essential_own(name, pv.sign, full_degree, is_day=is_day)
              for is_day in candidates}
    rep = scored[candidates[0]]
    assert rep is not None  # name ∈ CLASSICAL, essential_own не вернёт None
    if len({s.value for s in scored.values()}) == 1:
        return Result.computed(
            _rule("dignity.essential_own"), rep.value, stability="stable",
            body=name, peregrine=rep.peregrine, components=rep.components,
        )
    day, night = scored[True], scored[False]
    return Result.computed(
        _rule("dignity.essential_own"), sorted({day.value, night.value}), stability="range",
        body=name,
        day_value=day.value, night_value=night.value,
        day_peregrine=day.peregrine, night_peregrine=night.peregrine,
        day_components=day.components, night_components=night.components,
    )


def signals(chart: WesternChart) -> list[Result]:
    """Контракт продукта (data-model §1, решение №5): знак и дом тел, углы ASC/MC, куспиды
    домов (цельнознаковые — в `house_whole` тел; Плацидус — отдельные сигналы), аспекты.

    Без времени ASC/MC/куспиды — `not_computed: no_birth_time`; на полярной широте куспиды
    Плацидуса — `not_applicable_latitude` (G17-S2f: не подменяются Порфирием)."""
    rows: list[Result] = []
    for name, pv in chart.planets.items():
        rows.append(Result.computed(
            _rule("position"), pv.sign, stability=chart.stability,
            body=name, longitude=pv.longitude, house_whole=pv.house_whole,
            house_placidus=pv.house_placidus, retrograde=pv.retrograde,
        ))
    for a in chart.aspects:
        rows.append(Result.computed(
            _rule("aspect"), a.type, stability=chart.stability,
            bodies=(a.a, a.b), orb=a.orb, applying=a.applying, partile=a.partile,
        ))
    # углы ASC/MC (§2.4) — опоры домов и всей время-зависимой части
    for key, value in (("asc", chart.asc), ("mc", chart.mc)):
        if value is None:
            rows.append(Result.missing(_rule(f"angle.{key}"), "no_birth_time"))
        else:
            rows.append(Result.computed(
                _rule(f"angle.{key}"), sign_name(value), stability=chart.stability,
                longitude=round(value, 4),
            ))
    # секта (§3.2) и эссенциальные достоинства семи классических планет (§3.4)
    if chart.sect is None:
        rows.append(Result.missing(_rule("sect"), "no_birth_time"))
    else:
        rows.append(Result.computed(_rule("sect"), chart.sect, stability=chart.sect_stability))
    for name, pv in chart.planets.items():
        if name in CLASSICAL:
            rows.append(_dignity_row(name, pv, chart))
    # куспиды домов Плацидуса (§2.5)
    if chart.placidus is not None:
        for i, cusp in enumerate(chart.placidus):
            rows.append(Result.computed(
                _rule("house.cusp"), sign_name(cusp), stability=chart.stability,
                number=i + 1, longitude=round(cusp, 4),
            ))
    else:
        reason = "no_birth_time" if not chart.has_time else (
            chart.placidus_not_computed or "not_applicable_latitude")
        rows.append(Result.missing(_rule("house.cusp"), reason))
    return rows
