# ─────────────────────────────────────────────────────────────────────────────
# Stage 1 — сборка фронта (Telegram Mini App, React+Vite).
# vite build (outDir ../static) кладёт собранный SPA в /build/static.
# ─────────────────────────────────────────────────────────────────────────────
FROM node:20-slim AS frontend
WORKDIR /build/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# ─────────────────────────────────────────────────────────────────────────────
# Stage 2 — рантайм (FastAPI + aiogram-бот через webhook, Python 3.12).
# ─────────────────────────────────────────────────────────────────────────────
FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml alembic.ini ./
COPY src/ src/
COPY migrations/ migrations/
COPY scripts/ scripts/
COPY data/ data/

RUN pip install --no-cache-dir .

# Рантайм-данные, которых нет в git (ADR-001/B12): эфемериды JPL DE440s,
# база часовых поясов IANA, города GeoNames, солнечные термины HKO. Качаем в
# образ по манифесту (SHA-256 сверяется внутри скрипта).
RUN python scripts/fetch_vendor.py --group runtime

# Свежесобранный фронт из stage 1 — не берём закоммиченный static/ (он может
# отставать от исходников фронта).
COPY --from=frontend /build/static ./static

COPY docker/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

ENV PYTHONPATH=/app/src
EXPOSE 8000

ENTRYPOINT ["/entrypoint.sh"]
