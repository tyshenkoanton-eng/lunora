from datetime import date, time

from pydantic import BaseModel, Field


class NamePayload(BaseModel):
    surname: str = Field(max_length=100)
    given: str = Field(max_length=100)
    patronymic: str | None = Field(default=None, max_length=100)


class OnboardRequest(BaseModel):
    telegram_id: int
    name: str = Field(max_length=100)  # форма обращения (салютация)
    birth_date: date
    birth_time: time | None = None
    birth_time_precision: str = "unknown"
    birth_city: str = Field(max_length=200)
    birth_lat: float
    birth_lon: float
    timezone: str
    sex: str = Field(pattern="^[mf]$")  # F04: пол обязателен (да-юнь Ба-Цзы)
    name_birth: NamePayload  # F04: ФИО при рождении (контур имени нумерологии)
    name_current: NamePayload | None = None  # §3.5: дельта «при рождении → сейчас»
    place_id: str | None = None  # F02: реестр спорных поясов
    region: str | None = None
    init_data: str


class OnboardResponse(BaseModel):
    user_id: str
    chart: dict


class AskRequest(BaseModel):
    user_id: str
    thread_id: str | None = None
    question: str = Field(max_length=2000)


class AskResponse(BaseModel):
    thread_id: str
    answer: str
    category: str


class ChartResponse(BaseModel):
    western: dict
    vedic: dict
    chinese: dict
    numerology: dict
    summary: dict


class GeoResult(BaseModel):
    name: str
    lat: float
    lon: float
    timezone: str


class ReverseGeoResult(BaseModel):
    """Ответ реверс-геокодинга по точке (пин на карте): ближайший город и пояс.
    Координаты расчёта — это точка пользователя (lat/lon запроса), не города."""

    timezone: str
    nearby: str  # имя ближайшего города (для подписи)
    nearby_country: str
    distance_km: float


class InterpretationBlock(BaseModel):
    planet: str
    planet_ru: str
    sign: str
    sign_ru: str
    symbol: str
    house: int | None = None
    degree: float
    text: str


class PortraitResponse(BaseModel):
    blocks: list[InterpretationBlock]
    portrait: str
    # Три коротких тезиса для карусели на экране профиля (прототип pclaims).
    # Пусто, если модель не вернула их в структурном виде — фронт тогда
    # показывает цельный абзац portrait.
    claims: list[str] = []


# ── Контракт интерфейса: разбор элемента + инвентарь школы (S5-2) ──────────────
# Эти эндпоинты отдают ОБОБЩЁННЫЕ трактовки из data/interpretations/<школа>.json
# (без ПДн, без дословного текста источников). Персональные градусы элемента
# фронт накладывает отдельно из /api/chart — здесь их нет.

# Состояние разбора — fail-closed (ядро «считаемости»):
#   interpreted    — ячейка есть, показываем текст;
#   not_interpreted — элемент посчитан, но трактовки ещё нет (честная заглушка);
#   not_computed   — движок не посчитал элемент (ставит фронт, сверяя с /chart).
INTERPRETATION_STATES = ("interpreted", "not_interpreted", "not_computed")


class ProvenanceRef(BaseModel):
    """Провенанс одного голоса — только метаданные, без дословного текста."""

    author: str
    source: str
    bucket: str  # free | paid | grey


class ElementResponse(BaseModel):
    school: str
    key: str
    state: str  # см. INTERPRETATION_STATES
    factor: str | None = None
    slice: str | None = None
    text: str | None = None
    tone: str | None = None
    coverage: str | None = None  # ok | low_coverage
    status: str | None = None  # draft | review | approved
    references: list[ProvenanceRef] = Field(default_factory=list)
    note: str | None = None  # текст честной заглушки при not_interpreted


class SliceCount(BaseModel):
    slice: str
    count: int


class SchoolInventoryResponse(BaseModel):
    school: str
    available: bool
    cells_total: int
    coverage: dict[str, int]  # {"ok": N, "low_coverage": M}
    slices: list[SliceCount]


class SchoolsResponse(BaseModel):
    schools: list[str]  # все четыре школы
    available: list[str]  # у которых уже есть таблица трактовок


# ── Экран темы: разбор по одной из 11 тем (S5-6, прототип themeScreen) ──────────
# Персональный (строится из карты пользователя через narrative.build_plan), поэтому
# живёт в /api с авторизацией по initData — в отличие от обобщённого /api/i.
# Голоса школ — реальные тексты ячеек; «Трактовка Луноры» (lead/how/hinders) —
# свод, который формулирует модель; при недоступности модели — честный свод из
# тех же ячеек (fail-closed, экран всегда с содержанием).


class ThemeSchoolVoice(BaseModel):
    school: str  # western | vedic | bazi | numerology (для /api/i/element)
    name: str  # имя школы по-русски
    text: str  # выжимка голоса школы по теме (из ячеек, твоими словами)
    element_school: str  # школа для ссылки «Прочитать подробно» (= school)
    element_key: str  # ключ ведущей ячейки (western.sun.1 и т.п.)
    element_label: str  # подпись элемента для шапки разбора


class ThemeLuna(BaseModel):
    lead: str = ""  # ведущая фраза «Трактовки Луноры»
    how: str = ""  # подсекция TH1 (как устроено)
    hinders: str = ""  # подсекция «Что мешает»
    diverge: str = ""  # «Где школы расходятся» (пусто → секции нет)
    woven: bool = False  # True — свод собрала модель; False — честный свод из ячеек


class ThemeResponse(BaseModel):
    slug: str  # tCharacter … tCrisis (как на фронте)
    title: str
    subtitle: str
    th1: str  # заголовок первой подсекции «Трактовки Луноры»
    state: str  # ready (есть материал) | empty (тему пока не посчитать)
    luna: ThemeLuna = Field(default_factory=ThemeLuna)
    schools: list[ThemeSchoolVoice] = Field(default_factory=list)
    silent: list[str] = Field(default_factory=list)  # имена молчащих школ
    agreement_label: str = ""
    todo: list[str] = Field(default_factory=list)  # «Что с этим делать»
    medical: bool = False  # дисклеймер для темы «Энергия и здоровье»
