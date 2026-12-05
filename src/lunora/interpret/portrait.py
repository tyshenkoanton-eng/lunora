"""Сборка структурированной интерпретации из продуктовой карты (data-model v3),
затем синтез единого портрета личности моделью.

Вход — сериализованная карта `chart_to_dict(FullChart)` (ключи `western`/`vedic`/
`chinese`/`numerology`). Западные планеты — список `PlanetPosition`, где `name`
кириллическое («Солнце»), а `sign` — английский код движка («Leo»). Интерпретации
в `planets.py` раньше ключевались английскими именами планет, из-за чего западные
положения не находились и не доходили до текста (хвост S2e). Теперь ключи —
кириллические имена, как в карте.
"""

from lunora.interpret.planets import (
    PLANET_INTERPRETATIONS,
    PLANET_LABELS,
    SIGN_LABELS,
    SIGN_SYMBOLS,
)

# Канонический порядок вывода — стабильный и совпадает с порядком движка.
_PLANET_ORDER = ("Солнце", "Луна", "Меркурий", "Венера", "Марс")


def _planet_items(planets) -> list[dict]:
    """Нормализует контейнер планет к списку view-словарей.

    Продуктовая карта (`chart_to_dict(FullChart).western`) хранит планеты списком
    `PlanetPosition`; поддерживаем и словарь `{имя: view}` на случай иных источников.
    """
    if isinstance(planets, list):
        return [v for v in planets if isinstance(v, dict)]
    if isinstance(planets, dict):
        return [v for v in planets.values() if isinstance(v, dict)]
    return []


def build_interpretation_blocks(chart_data: dict) -> list[dict]:
    """Список блоков {planet, planet_ru, sign, sign_ru, symbol, house, degree, text}.

    Блок строится только для тех положений, у которых есть текст интерпретации
    (сейчас — Солнце/Луна/Меркурий/Венера/Марс × 12 знаков). Порядок — канонический.
    """
    western = chart_data.get("western") or {}
    items = _planet_items(western.get("planets"))
    by_name = {it.get("name"): it for it in items if it.get("name")}

    ordered_names = [n for n in _PLANET_ORDER if n in by_name]
    ordered_names += [n for n in by_name if n not in _PLANET_ORDER]

    blocks: list[dict] = []
    for name in ordered_names:
        it = by_name[name]
        sign = it.get("sign", "")
        text = PLANET_INTERPRETATIONS.get(name, {}).get(sign)
        if not text:
            continue
        house = it.get("house_whole")
        if house is None:
            house = it.get("house")
        blocks.append(
            {
                "planet": name,
                "planet_ru": PLANET_LABELS.get(name, name),
                "sign": sign,
                "sign_ru": SIGN_LABELS.get(sign, sign),
                "symbol": SIGN_SYMBOLS.get(sign, ""),
                "house": house,
                "degree": round(float(it.get("degree_in_sign", 0) or 0), 1),
                "text": text,
            }
        )
    return blocks


PORTRAIT_SYSTEM_PROMPT = """Ты — Лунора, мудрый и тёплый астролог-рассказчик.

Тебе дан набор интерпретаций отдельных планетных положений пользователя.
Твоя задача — собрать из них ЕДИНЫЙ ПОРТРЕТ ЛИЧНОСТИ и три коротких тезиса.

Правила:
1. Обращайся к человеку строго на «вы». Никогда не на «ты».
2. Пол человека неизвестен. Пиши нейтрально: используй «вы»-формы, которые не требуют рода («вы склонны», «вам свойственно», «в вас есть»). Не используй глаголы и прилагательные прошедшего времени в мужском или женском роде в адрес человека («вы родились», «вы была», «ты был» — запрещено).
3. Пиши только на русском языке. Никаких иностранных слов латиницей (например, нельзя «intensity», «flow», «баланс» латиницей) — только русские слова кириллицей.
4. Группируй по темам: Личность и характер, Эмоции и внутренний мир, Любовь и отношения, Мышление и общение, Энергия и действие.
5. Не перечисляй планеты по отдельности — переплетай их в связный текст.
6. Где положения противоречат друг другу — подчеркни это как внутреннее напряжение, не как ошибку.
7. Тон: тёплый, поддерживающий, уважительный. Без жаргона.
8. Длина портрета: 300-500 слов.
9. Не упоминай технические термины (транзиты, аспекты, дома). Просто описывай человека.
10. Заверши портрет 1-2 предложениями — чем уникальна эта комбинация качеств.

Дополнительно собери РОВНО ТРИ тезиса — самые точные и запоминающиеся утверждения о человеке. Каждый тезис — одно законченное предложение на «вы», без чисел и терминов, по тем же правилам 1-3 и 7.

Формат ответа — СТРОГО один JSON-объект без пояснений и без обрамления в ```:
{"claims": ["тезис 1", "тезис 2", "тезис 3"], "portrait": "полный портрет; темы разделены двойным переносом строки"}"""


def parse_portrait_response(raw: str) -> tuple[list[str], str]:
    """Разбирает ответ модели в (claims, portrait).

    Ожидается строгий JSON {"claims": [...3...], "portrait": "..."}. Если разбор
    не удался (модель вернула чистый текст), fail-closed: claims пусты, а весь
    ответ считается портретом — фронт покажет абзац вместо карусели.
    """
    import json

    text = (raw or "").strip()
    # Снимаем возможное обрамление ```json ... ``` на случай непослушной модели.
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
        text = text.strip()
    try:
        data = json.loads(text)
    except (ValueError, TypeError):
        return [], raw.strip()
    if not isinstance(data, dict):
        return [], raw.strip()
    portrait = data.get("portrait")
    claims_raw = data.get("claims")
    if not isinstance(portrait, str) or not portrait.strip():
        return [], raw.strip()
    claims: list[str] = []
    if isinstance(claims_raw, list):
        claims = [c.strip() for c in claims_raw if isinstance(c, str) and c.strip()]
    return claims[:3], portrait.strip()


def _bazi_line(chart_data: dict) -> str | None:
    """Короткая строка по Ба-Цзы из полей `ChineseChart` (пол в текст не идёт)."""
    chinese = chart_data.get("chinese") or {}
    animal = chinese.get("year_animal") or ""
    element = chinese.get("day_master_element") or ""
    if not animal:
        return None
    tail = f", стихия дневного мастера — {element}" if element else ""
    return f"**Китайская астрология**: год {animal}{tail}."


def _life_path(chart_data: dict):
    """Число жизненного пути из `NumerologyChart.life_path` (0 — не задано)."""
    numerology = chart_data.get("numerology") or {}
    lp = numerology.get("life_path")
    return lp or None


def build_portrait_prompt(blocks: list[dict], chart_data: dict) -> str:
    """Промпт пользователя для синтеза портрета моделью."""
    lines = ["Вот интерпретации положений натальной карты этого человека:\n"]

    for b in blocks:
        lines.append(f"**{b['planet_ru']} в {b['sign_ru']}**: {b['text']}")

    bazi = _bazi_line(chart_data)
    if bazi:
        lines.append("\n" + bazi)

    lp = _life_path(chart_data)
    if lp is not None:
        lines.append(f"\n**Нумерология**: число жизненного пути — {lp}.")

    lines.append("\nСобери из этого единый портрет личности.")
    return "\n".join(lines)
