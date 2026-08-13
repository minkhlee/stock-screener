@echo off
REM Quick local helpers for Windows

if "%1"=="up" (
  docker compose up --build
  goto :eof
)
if "%1"=="down" (
  docker compose down
  goto :eof
)
if "%1"=="demo" (
  docker compose exec backend python -m ingestion.seed_demo
  goto :eof
)
if "%1"=="test" (
  cd backend
  if exist .venv\Scripts\python.exe (
    .venv\Scripts\python.exe -m pytest -q
  ) else (
    python -m pytest -q
  )
  goto :eof
)
if "%1"=="api" (
  cd backend
  uvicorn app.main:app --reload --port 8000
  goto :eof
)

echo Usage: scripts\dev.bat [up^|down^|demo^|test^|api]
