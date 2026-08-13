import asyncio
import logging
from typing import Any

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


async def send_webhook(url: str, payload: dict[str, Any]) -> None:
    last_error: Exception | None = None

    for attempt in range(1, settings.webhook_max_attempts + 1):
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.post(url, json=payload)
                response.raise_for_status()
            logger.info("webhook ok url=%s attempt=%s", url, attempt)
            return
        except Exception as exc:
            last_error = exc
            logger.warning(
                "webhook failed url=%s attempt=%s/%s error=%s",
                url,
                attempt,
                settings.webhook_max_attempts,
                exc,
            )
            if attempt < settings.webhook_max_attempts:
                delay = settings.webhook_backoff_base * (2 ** (attempt - 1))
                await asyncio.sleep(delay)

    assert last_error is not None
    raise last_error
