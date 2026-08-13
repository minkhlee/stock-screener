"""Background ingestion worker with APScheduler."""

from __future__ import annotations

import logging
import signal
import sys
import time

from apscheduler.schedulers.background import BackgroundScheduler

from app.config import get_settings
from app.database import SessionLocal, init_db
from ingestion.jobs import ingest_all_symbols, ingest_prices_only, ingest_universe
from scoring.engine import run_scoring

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("ingestion.worker")


def job_daily_prices() -> None:
    logger.info("Starting daily price ingestion")
    db = SessionLocal()
    try:
        n = ingest_prices_only(db)
        logger.info("Price ingestion done: %d symbols", n)
        run_scoring(db)
    finally:
        db.close()


def job_weekly_fundamentals() -> None:
    logger.info("Starting weekly fundamentals ingestion")
    db = SessionLocal()
    try:
        ingest_universe(db)
        n = ingest_all_symbols(db)
        logger.info("Fundamentals ingestion done: %d symbols", n)
        run_scoring(db)
    finally:
        db.close()


def main() -> None:
    settings = get_settings()
    init_db()
    scheduler = BackgroundScheduler(timezone="Asia/Ho_Chi_Minh")
    # After market close ~15:30 VN; run prices at 16:30
    scheduler.add_job(job_daily_prices, "cron", hour=16, minute=30, id="daily_prices")
    # Weekly fundamentals Sunday 02:00
    scheduler.add_job(job_weekly_fundamentals, "cron", day_of_week="sun", hour=2, minute=0, id="weekly_fundamentals")
    scheduler.start()
    logger.info("Ingestion worker started (scheduler=%s)", settings.enable_scheduler)

    # Kick off a light bootstrap if DB empty
    db = SessionLocal()
    try:
        from sqlalchemy import func, select

        from db.models import Company

        count = db.scalar(select(func.count()).select_from(Company)) or 0
        if count == 0:
            logger.info("Empty DB — seeding universe + sample symbols")
            ingest_universe(db)
            sample = ["VNM", "FPT", "VCB", "HPG", "MWG", "TCB", "MBB", "SSI", "HDB", "ACB"]
            ingest_all_symbols(db, symbols=sample)
            run_scoring(db)
    finally:
        db.close()

    stop = False

    def _stop(*_args):
        nonlocal stop
        stop = True

    signal.signal(signal.SIGINT, _stop)
    signal.signal(signal.SIGTERM, _stop)
    while not stop:
        time.sleep(1)
    scheduler.shutdown(wait=False)
    logger.info("Worker stopped")


if __name__ == "__main__":
    main()
