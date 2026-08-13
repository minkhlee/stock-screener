"""API tests with SQLite in-memory."""

from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from db.models import Company, DerivedMetric, Score


@pytest.fixture()
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()
    company = Company(symbol="FPT", name="FPT Corp", exchange="HOSE", industry="Technology")
    db.add(company)
    db.flush()
    db.add(
        Score(
            company_id=company.id,
            strategy="overall",
            total_score=82.5,
            grade="A",
            recommendation="buy",
            fair_value=120000,
            fair_value_low=100000,
            fair_value_high=140000,
            current_price=105000,
            margin_of_safety=0.125,
            as_of_date=date.today(),
            component_scores='{"value":70,"growth":80,"dividend":60,"quality":90}',
        )
    )
    db.add(
        Score(
            company_id=company.id,
            strategy="growth",
            total_score=80,
            grade="A",
            recommendation="buy",
            current_price=105000,
            as_of_date=date.today(),
        )
    )
    db.add(
        DerivedMetric(
            company_id=company.id, metric_key="roe", value=0.28, as_of_date=date.today()
        )
    )
    db.add(
        DerivedMetric(
            company_id=company.id, metric_key="pe", value=18.5, as_of_date=date.today()
        )
    )
    db.commit()

    def override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    # raise_server_exceptions=False avoids startup DB hard-fail noise in CI without Postgres
    with TestClient(app, raise_server_exceptions=True) as c:
        yield c
    app.dependency_overrides.clear()
    db.close()


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_list_stocks(client):
    resp = client.get("/stocks")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) >= 1
    assert data[0]["symbol"] == "FPT"


def test_screener(client):
    resp = client.get("/screener/overall")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] >= 1
    assert body["items"][0]["symbol"] == "FPT"


def test_stock_detail(client):
    resp = client.get("/stocks/FPT")
    assert resp.status_code == 200
    body = resp.json()
    assert body["company"]["symbol"] == "FPT"
    assert len(body["scores"]) >= 1
