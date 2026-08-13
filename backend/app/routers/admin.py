from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import SessionLocal, get_db
from ingestion.jobs import ingest_all_symbols, ingest_symbol, ingest_universe
from scoring.engine import run_scoring

router = APIRouter(prefix="/admin", tags=["admin"])


class SeedRequest(BaseModel):
    symbols: list[str] | None = None
    limit: int | None = Field(default=20, ge=1, le=500)
    run_scoring: bool = True


def _run_seed(symbols: list[str] | None, limit: int | None, do_score: bool) -> None:
    db = SessionLocal()
    try:
        ingest_universe(db)
        if symbols:
            ingest_all_symbols(db, symbols=symbols)
        else:
            ingest_all_symbols(db, limit=limit)
        if do_score:
            run_scoring(db, symbols=symbols)
    finally:
        db.close()


@router.post("/seed")
def seed(body: SeedRequest, background_tasks: BackgroundTasks):
    background_tasks.add_task(_run_seed, body.symbols, body.limit, body.run_scoring)
    return {
        "status": "started",
        "symbols": body.symbols,
        "limit": body.limit,
        "message": "Ingestion started in background. Check /docs and /stocks later.",
    }


@router.post("/ingest/{symbol}")
def ingest_one(symbol: str, db: Session = Depends(get_db)):
    try:
        result = ingest_symbol(db, symbol.upper())
        run_scoring(db, symbols=[symbol.upper()])
        return {
            "symbol": symbol.upper(),
            "statements": len(result.statements),
            "ratios": len(result.ratios),
            "prices": len(result.prices),
            "errors": result.errors,
        }
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(500, str(exc)) from exc


@router.post("/score")
def score_all(db: Session = Depends(get_db)):
    n = run_scoring(db)
    return {"scored": n}
