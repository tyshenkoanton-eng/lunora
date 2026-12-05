"""G17-S5: разбор ответа модели для портрета в (claims, portrait).

Карусель на экране профиля (прототип pclaims) берёт три тезиса из /api/portrait.
Модель просят вернуть строгий JSON {"claims": [...], "portrait": "..."}.
Разбор fail-closed: при любом сбое claims пусты, весь ответ — портрет
(фронт тогда показывает абзац, а не карусель).
"""

from lunora.interpret.portrait import parse_portrait_response


def test_valid_json_returns_claims_and_portrait():
    raw = (
        '{"claims": ["Вы держите удар дольше других.", '
        '"Вы подпускаете медленно.", "Вы цените труд выше слов."], '
        '"portrait": "Первый абзац.\\n\\nВторой абзац."}'
    )
    claims, portrait = parse_portrait_response(raw)
    assert claims == [
        "Вы держите удар дольше других.",
        "Вы подпускаете медленно.",
        "Вы цените труд выше слов.",
    ]
    assert portrait == "Первый абзац.\n\nВторой абзац."


def test_strips_code_fence():
    raw = '```json\n{"claims": ["Один."], "portrait": "Текст."}\n```'
    claims, portrait = parse_portrait_response(raw)
    assert claims == ["Один."]
    assert portrait == "Текст."


def test_plain_text_fallback_no_claims():
    raw = "Просто текст портрета без JSON, двумя предложениями. И ещё одно."
    claims, portrait = parse_portrait_response(raw)
    assert claims == []
    assert portrait == raw.strip()


def test_more_than_three_claims_truncated():
    raw = '{"claims": ["а", "б", "в", "г"], "portrait": "Текст."}'
    claims, portrait = parse_portrait_response(raw)
    assert claims == ["а", "б", "в"]
    assert portrait == "Текст."


def test_empty_portrait_is_fallback():
    raw = '{"claims": ["а"], "portrait": "   "}'
    claims, portrait = parse_portrait_response(raw)
    assert claims == []
    assert portrait == raw.strip()


def test_non_string_claims_filtered():
    raw = '{"claims": ["ок", 5, null, "два"], "portrait": "Текст."}'
    claims, portrait = parse_portrait_response(raw)
    assert claims == ["ок", "два"]
