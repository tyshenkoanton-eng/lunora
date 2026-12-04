import asyncio
import logging
from contextlib import asynccontextmanager, suppress
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from lunora.api.interpretation import router as interpretation_router
from lunora.api.routes import router
from lunora.bot.setup import bot, dp
from lunora.config import settings
from lunora.db import engine

log = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    polling_task = None
    if settings.bot_token:
        await bot.delete_webhook(drop_pending_updates=True)
        if settings.webhook_base_url:
            webhook_url = f"{settings.webhook_base_url}/webhook"
            await bot.set_webhook(webhook_url)
            log.info("Webhook set: %s", webhook_url)
        else:
            polling_task = asyncio.create_task(dp.start_polling(bot))
            log.info("Started polling mode")
    yield
    if polling_task is not None:
        dp.shutdown.set()
        polling_task.cancel()
        with suppress(asyncio.CancelledError):
            await polling_task
    if settings.bot_token:
        await bot.session.close()
    await engine.dispose()


# Нативную OpenTelemetry-телеметрию FastAPI выключаем явно: мы её не используем,
# а при установленном opentelemetry-sdk она включается сама и падает на рассинхроне
# версий otel (get_logger). Отключение детерминирует поведение во всех средах.
app = FastAPI(
    title="Lunora",
    version="0.1.0",
    lifespan=lifespan,
    telemetry={"tracing": False, "metrics": False, "logs": False},
)
app.include_router(router)
app.include_router(interpretation_router)


@app.get("/health")
async def health():
    return {"status": "ok"}


_static = Path(__file__).resolve().parent.parent.parent.parent / "static"
if _static.is_dir():
    app.mount("/", StaticFiles(directory=str(_static), html=True), name="static")
