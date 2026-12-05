# G17-S5 — Деплой staging мини-апа в Telegram

Цель: открыть Lunora как Telegram Mini App на боевом боте `@lunerabrainbot`,
чтобы смотреть прогресс интерфейса вживую. Всё на домене `lun-ra.ru`.

Приложение **уже** мини-ап: фронт (React+Vite) ходит в API с `initData`, бот
отдаёт кнопку «Открыть Lunora» с `web_app`, стек поднимается одним
`docker compose`. Отдельного «делать мини-ап» не требуется.

## Что нужно на сервере
- Docker + docker compose.
- DNS: `A`-запись `lun-ra.ru` → IP сервера (Caddy сам возьмёт TLS-сертификат).
- Открытые порты 80 и 443.
- Доступ в интернет на этапе сборки (качаются эфемериды JPL, tz IANA,
  города GeoNames, солнечные термины HKO — публичные хосты).

## Шаги

1. **Склонировать репозиторий и ветку:**
   ```bash
   git clone https://github.com/tyshenkoanton-eng/lunora.git
   cd lunora
   # после мержа PR — ветка main; до мержа — ветка этого PR
   ```

2. **Заполнить `.env`** (скопировать из `.env.example`):
   ```bash
   cp .env.example .env
   ```
   Заполнить секреты:
   - `LUNORA_BOT_TOKEN` — токен `@lunerabrainbot` от @BotFather.
   - `LUNORA_LLM_API_KEY` — ключ OpenRouter (для живого текста/чата; баланс низкий — пополнить).
   - `LUNORA_CALC_SERVER_PEPPER` — длинная случайная строка (например `openssl rand -hex 32`).
   - `LUNORA_WEBAPP_URL=https://lun-ra.ru` и `LUNORA_WEBHOOK_BASE_URL=https://lun-ra.ru` — уже стоят в примере.
   - `LUNORA_DATABASE_URL` / `LUNORA_REDIS_URL` — не трогать, их задаёт compose на сервисы.

3. **Поднять стек:**
   ```bash
   docker compose up -d --build
   ```
   При старте контейнер `api`:
   - накатывает миграции (`alembic upgrade head`, в entrypoint);
   - ставит вебхук Telegram на `https://lun-ra.ru/webhook` (из `LUNORA_WEBHOOK_BASE_URL`).

   Сборка образа сама качает эфемериды и справочники (`fetch_vendor --group runtime`)
   и собирает свежий фронт (vite) — закоммиченный `static/` не используется.

4. **Проверить:**
   ```bash
   docker compose ps                 # все сервисы healthy/running
   docker compose logs -f api        # «Webhook set: https://lun-ra.ru/webhook»
   curl https://lun-ra.ru/api/i/schools   # инвентарь школ — JSON
   ```

5. **Открыть в Telegram:** написать `@lunerabrainbot` команду `/start` →
   кнопка «🔮 Открыть Lunora» → онбординг → профиль → чертежи.

## Что живое, что заглушка (на текущем main)
- **Живое:** онбординг, расчёт карты (4 движка), профиль «Коротко о вас»,
  4 интерактивных чертежа (запад/веда/Ба-Цзы/нумерология), разбор элемента
  (трактовка или честная заглушка).
- **Заглушки:** экраны тем (нужен narrative-движок S4-4, его в main ещё нет);
  вкладки «Сегодня»/«Чаты»/«Разборы» — плейсхолдеры.

Каждый слитый слайс попадает в staging при `git pull && docker compose up -d --build`.

## Обновление staging после мержа слайса
```bash
git pull
docker compose up -d --build
```

## Типичные грабли
- **Нет HTTPS/сертификата:** проверить, что DNS `lun-ra.ru` указывает на сервер и
  порты 80/443 открыты — Caddy берёт сертификат автоматически.
- **Бот не отвечает:** `LUNORA_BOT_TOKEN` пуст или вебхук не встал — смотреть
  `docker compose logs api`; вебхук виден в `getWebhookInfo`.
- **Пустой ответ LLM:** низкий баланс OpenRouter или неверный `LUNORA_LLM_API_KEY`.
- **`/api/chart` падает:** образ собран без эфемерид — пересобрать с интернетом
  (`fetch_vendor` в Dockerfile качает `de440s.bsp` и справочники).
