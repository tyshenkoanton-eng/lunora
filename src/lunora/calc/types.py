"""Контракт входа и хранимой карты (G17-S2f, v1-контракт P3).

`BirthData` несёт пол и ФИО при рождении — ПДн, которые входят в детерминированные движки и
в хранимую карту, но НЕ уходят в LLM-пакет и аналитику (152-ФЗ, ARCHITECTURE §5.6). Каждая
время-зависимая дискретная величина несёт тег `stability` (ARCHITECTURE §4.5); непосчитанные
величины — явный `not_computed` с причиной (ENGINE-SPEC §1.2), не молчаливый пропуск и не
`computed(None)` (F09).
"""

from dataclasses import dataclass, field
from datetime import date, time
from enum import StrEnum
from typing import Any

from lunora.engines.numerology import FullName


class BirthTimePrecision(StrEnum):
    EXACT = "exact"
    APPROXIMATE_30 = "approximate_30"
    APPROXIMATE_60 = "approximate_60"
    APPROXIMATE = "approximate"
    UNKNOWN = "unknown"


# допуск местного времени в минутах по точности (ARCHITECTURE §4.5)
PRECISION_TOLERANCE: dict[BirthTimePrecision, int | None] = {
    BirthTimePrecision.EXACT: 0,
    BirthTimePrecision.APPROXIMATE_30: 30,
    BirthTimePrecision.APPROXIMATE_60: 60,
    BirthTimePrecision.APPROXIMATE: 180,  # «± 3 часа» (§4.5)
    BirthTimePrecision.UNKNOWN: None,  # время не задано — сутки целиком
}


@dataclass(frozen=True)
class BirthData:
    """Вход расчёта. `sex` и `full_name` обязательны (решения Антона по F04, 2026-11-22).

    `name` — форма обращения (салютация) для показа; `full_name` — ФИО при рождении для
    контура имени; `name_current` — текущее ФИО для дельты «при рождении → сейчас» (§3.5).
    `place_id`/`region` ведут к реестру спорных поясов (tz_disputes, F02).
    """

    birth_date: date
    birth_time: time | None
    precision: BirthTimePrecision
    lat: float
    lon: float
    timezone: str
    sex: str  # 'm' | 'f'
    full_name: FullName
    name: str = ""
    name_current: FullName | None = None
    place_id: str | None = None
    region: str | None = None

    @property
    def tolerance_minutes(self) -> int | None:
        return PRECISION_TOLERANCE.get(self.precision, 0)


@dataclass
class PlanetPosition:
    name: str
    longitude: float
    sign: str
    degree_in_sign: float
    house: int | None = None  # дом светила (запад — Плацидус; веда — бхава)
    house_whole: int | None = None  # дом по цельным знакам (§2.5)
    stability: str = "stable"
    values: list[Any] | None = None  # при range — варианты знака на интервале
    near_boundary: bool = False  # F11: близко к границе раши/накшатры (ведич.), отдельно от range
    navamsa: str | None = None  # D9 (веда, §4.4)
    dashamsa: str | None = None  # D10 (веда, §4.4)
    # §4.5 (B-6): устойчивость варги — деление 3°20′ (D9) мельче знака, поэтому варга может
    # смениться в пределах допуска времени даже при стабильном раши.
    navamsa_stability: str = "stable"
    dashamsa_stability: str = "stable"
    retrograde: bool = False
    dignity: str | None = None  # веда §4.5: класс достоинства грахи (exalted/own/… или дружба)


@dataclass
class HousePosition:
    number: int
    longitude: float
    sign: str
    stability: str = "stable"
    values: list[Any] | None = None


@dataclass
class Aspect:
    planet1: str
    planet2: str
    aspect_type: str
    angle: float
    orb: float
    # §4.5: «range», если аспект образуется/разрывается в пределах допуска времени (B-6).
    stability: str = "stable"


@dataclass
class Angle:
    sign: str
    longitude: float
    stability: str = "stable"
    values: list[Any] | None = None


@dataclass
class EssentialDignity:
    """Эссенциальный балл планеты по Лилли (§3.4). `value` — число (или пара при `range`
    секты); `components` — применённые достоинства; `peregrine` — ни одного из пяти."""

    name: str
    value: Any  # int при stable, list[int] при range (секта неопределена)
    stability: str = "stable"
    peregrine: bool = False
    components: dict[str, int] = field(default_factory=dict)
    # §3.4 (ревью движка m-1): при `range` (секта неизвестна/неустойчива) триплицитет и перегрин
    # зависят от секты — храним состав обоих вариантов, чтобы не терять разбор достоинств там,
    # где он неоднозначен. `peregrine` при range = перегрин хотя бы в одной секте.
    day_components: dict[str, int] = field(default_factory=dict)
    night_components: dict[str, int] = field(default_factory=dict)


@dataclass
class WesternChart:
    planets: list[PlanetPosition] = field(default_factory=list)
    houses: list[HousePosition] = field(default_factory=list)
    aspects: list[Aspect] = field(default_factory=list)
    asc: Angle | None = None  # §2.4
    mc: Angle | None = None
    sect: str | None = None  # §3.2 «дневная»/«ночная»; None — no_birth_time (в not_computed)
    sect_stability: str = "stable"  # «range» у горизонта (GW-06)
    dignities: list[EssentialDignity] = field(default_factory=list)  # §3.4, 7 классических
    houses_not_computed: str | None = None  # no_birth_time | not_applicable_latitude
    # явный манифест непосчитанных v1-величин (data-model: not_computed с причиной, не пропуск)
    not_computed: dict[str, str] = field(default_factory=dict)


@dataclass
class Nakshatra:
    name: str
    pada: int | None  # M1: None = not_computed без времени (пада мельче накшатры, §1.5)
    lord: str
    stability: str = "stable"
    near_boundary: bool = False


@dataclass
class DashaPeriod:
    planet: str
    start_year: float
    end_year: float
    years: float


@dataclass
class Yoga:
    """Йога карты (§4.6, детектор I): каноническое имя, семейство, грахи-образователи, правило."""

    name: str
    family: str  # pancha_mahapurusha | sun_mercury
    givers: list[str] = field(default_factory=list)
    rule: str = ""
    # §4.5: «range», если йога появляется/исчезает в пределах допуска времени (B-6) —
    # напр. Махапуруша зависит от кендры, а лагна у быстрого асцендента может сместить знак.
    stability: str = "stable"


@dataclass
class VedicChart:
    planets: list[PlanetPosition] = field(default_factory=list)
    yogas: list[Yoga] = field(default_factory=list)  # §4.6 (детектор I)
    ayanamsha: float = 0.0
    moon_nakshatra: Nakshatra | None = None
    dasha_periods: list[DashaPeriod] = field(default_factory=list)
    dasha_stability: str = "stable"
    active_maha: str | None = None  # активная махадаша (§4.3)
    active_antara: str | None = None  # активная антардаша
    lagna_sign: str | None = None
    lagna_stability: str = "stable"
    lagna_values: list[Any] | None = None
    dasha_not_computed: str | None = None  # no_birth_time
    not_computed: dict[str, str] = field(default_factory=dict)


@dataclass
class BaziPillar:
    stem: str
    branch: str
    element: str
    yin_yang: str
    animal: str = ""
    stability: str = "stable"
    values: list[Any] | None = None


@dataclass
class HiddenStem:
    """Один скрытый ствол ветви (§5.6): ствол, стихия, вес, полярность."""

    stem: str
    element: str
    weight: float
    yang: bool


@dataclass
class HiddenStemsPillar:
    """Скрытые стволы одной ветви столпа (§5.6)."""

    pillar: str  # year | month | day | hour
    branch: str
    stems: list[HiddenStem] = field(default_factory=list)


@dataclass
class TenGod:
    """Один из десяти богов (§5.8): позиция, источник ствола, сам ствол, бог и вес (у скрытых)."""

    position: str  # year.stem | month.hidden.0 | ...
    source: str  # manifest | hidden
    stem: str
    god: str
    weight: float | None = None


@dataclass
class DayMasterRoot:
    """§5.11: корень господина дня — скрытый ствол его стихии в ветви и его уровень."""

    pillar: str  # year | month | day | hour
    level: str  # main | middle | residual


@dataclass
class DayMasterStrength:
    """§5.11: сила господина дня — три признака (сезон/корни/опора) + свод «ведущий сезон».

    Свод (`strength_class`) — авторское правило Луноры 0.2.0, `can_vote: false` до подписи
    практика: strong ⇔ сезон И (корни ИЛИ опора); weak ⇔ ни один; иначе mixed («молчит»)."""

    season_support: bool
    season_state: str  # 旺 | 相 | 休 | 囚 | 死
    roots: list[DayMasterRoot]
    roots_support: bool
    support_stems: list[str]
    support: bool
    strength_class: str  # strong | weak | mixed
    # допуск к голосованию (ревью S4-2 B-03): свод экспериментальный → в консенсус не идёт
    can_vote: bool = False
    method_status: str = "experimental"
    # §4.5 (B-6): «range», если свод меняется в допуске времени (столп часа/дня сместился).
    stability: str = "stable"


@dataclass
class DaYun:
    direction: str  # 順 | 逆
    entry_date: str  # ISO
    entry_years: int
    decades: list[str] = field(default_factory=list)


@dataclass
class ChineseChart:
    year_pillar: BaziPillar | None = None
    month_pillar: BaziPillar | None = None
    day_pillar: BaziPillar | None = None
    hour_pillar: BaziPillar | None = None
    day_master: str = ""
    day_master_element: str = ""
    day_master_yin_yang: str = ""
    year_animal: str = ""
    # F10: счёт стихий только видимых стволов (исторический; полный баланс — поля ниже)
    visible_stem_counts: dict[str, int] = field(default_factory=dict)
    # §5.6/§5.7 (S4-2b): скрытые стволы и два счётчика стихий со скрытыми стволами
    hidden_stems: list[HiddenStemsPillar] = field(default_factory=list)
    element_count8: dict[str, int] = field(default_factory=dict)  # 4 ствола + 4 ветви главным ци
    element_weighted: dict[str, float] = field(default_factory=dict)  # ветви по весам §5.6
    elements_hidden_only: list[str] = field(default_factory=list)  # 0 в count8, но есть в скрытых
    ten_gods: list[TenGod] = field(default_factory=list)  # §5.8 для проявленных и скрытых стволов
    month_command: str = ""  # §5.8 бог главного скрытого ствола ветви месяца
    dm_strength: DayMasterStrength | None = None  # §5.11 (S4-2f) сила ГД, свод can_vote:false
    dayun: DaYun | None = None
    dayun_not_computed: str | None = None  # no_sex | no_birth_time
    pillars_not_computed: str | None = None  # no_birth_time (день/час)
    not_computed: dict[str, str] = field(default_factory=dict)


@dataclass
class NumeroSignal:
    """Канонический носитель одной величины нумерологии в продукте (ревью S4-2 B-03/M-11):
    чтобы НИ ОДИН результат движка не терялся молча. UI-проекция (поля ниже) — отдельно."""

    rule_id: str
    value: Any | None = None
    stability: str = "stable"
    not_computed: str | None = None
    can_vote: bool = True
    method_status: str = "canonical"


@dataclass
class PythagorasSquare:
    cells: dict[int, int] = field(default_factory=dict)
    working_numbers: tuple[int, int, int, int] = (0, 0, 0, 0)
    era: str = "classic"  # classic | post2000 (§5.2 Александров, стр. 51–55)
    # оверлей «потенциалов» для 2000+ (конвенция «после 2000»): НЕ единый квадрат, а возможности
    potential_threshold: int | None = None  # N цифр в линии для доп. цифры (период тысячелетия)
    potential_lines: list[str] = field(default_factory=list)  # линии, дающие опциональную цифру


@dataclass
class NameNumber:
    """Одно число имени: значение либо явная причина not_computed (F09)."""

    value: int | None = None
    not_computed: str | None = None
    stability: str = "stable"


@dataclass
class NumerologyChart:
    life_path: int = 0
    birthday_number: int = 0
    pythagoras: PythagorasSquare | None = None
    square_not_computed: str | None = None  # rule_not_formalized (после 2000)
    # контур имени (F04): Выражение/Сердце/Облик/Зрелость
    name_numbers: dict[str, NameNumber] = field(default_factory=dict)
    # дельта «при рождении → сейчас» (§3.5): None, если name_current не задан
    name_change: dict[str, Any] | None = None
    # канонический набор ВСЕХ сигналов нумерологии (B-03): ничего не теряется молча
    signals: list[NumeroSignal] = field(default_factory=list)
    not_computed: dict[str, str] = field(default_factory=dict)


@dataclass
class FullChart:
    western: WesternChart | None = None
    vedic: VedicChart | None = None
    chinese: ChineseChart | None = None
    numerology: NumerologyChart | None = None
