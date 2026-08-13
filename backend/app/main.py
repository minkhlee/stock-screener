from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import init_db
from app.routers import admin, health, stocks

settings = get_settings()

app = FastAPI(
    title="Stock Screener API",
    description=(
        "API lọc, phân tích và chấm điểm cổ phiếu Việt Nam dựa trên chỉ số tài chính cơ bản. "
        "Giá khuyến nghị chỉ mang tính tham khảo, không phải lời khuyên đầu tư."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.api_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(stocks.router)
app.include_router(admin.router)


@app.on_event("startup")
def on_startup() -> None:
    try:
        init_db()
    except Exception as exc:  # noqa: BLE001
        # Allow API process to start even if DB is temporarily unavailable
        import logging

        logging.getLogger(__name__).warning("init_db failed on startup: %s", exc)


@app.get("/")
def root():
    return {
        "name": "Stock Screener API",
        "docs": "/docs",
        "health": "/health",
        "disclaimer": "Thông tin chỉ mang tính tham khảo, không phải khuyến nghị đầu tư.",
    }
