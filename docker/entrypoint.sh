#!/bin/sh
# Точка входа контейнера api: сначала миграции БД, потом запуск приложения.
# Миграции идемпотентны (alembic upgrade head), повторный запуск безопасен.
set -e

echo "[entrypoint] alembic upgrade head"
alembic upgrade head

echo "[entrypoint] запуск Lunora (FastAPI + webhook-бот)"
exec python -m lunora.main
