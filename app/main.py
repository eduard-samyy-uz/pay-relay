from fastapi import FastAPI

from app.api.payments import router as payments_router
from app.config import settings

app = FastAPI(title=settings.app_name, debug=settings.debug)
app.include_router(payments_router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
