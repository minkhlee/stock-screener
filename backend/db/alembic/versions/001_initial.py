"""Initial schema for stock screener."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "companies",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("symbol", sa.String(16), nullable=False, unique=True),
        sa.Column("name", sa.String(255)),
        sa.Column("exchange", sa.String(16)),
        sa.Column("industry", sa.String(128)),
        sa.Column("sector", sa.String(128)),
        sa.Column("listing_date", sa.Date()),
        sa.Column("source", sa.String(32)),
        sa.Column("updated_at", sa.DateTime()),
    )
    op.create_index("ix_companies_symbol", "companies", ["symbol"])
    op.create_index("ix_companies_exchange", "companies", ["exchange"])
    op.create_index("ix_companies_industry", "companies", ["industry"])

    op.create_table(
        "financial_items",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id"), nullable=False),
        sa.Column("statement_type", sa.String(32), nullable=False),
        sa.Column("item_key", sa.String(64), nullable=False),
        sa.Column("item_label", sa.String(255)),
        sa.Column("period", sa.String(16), nullable=False),
        sa.Column("period_type", sa.String(8), nullable=False),
        sa.Column("value", sa.Float()),
        sa.Column("source", sa.String(32), nullable=False),
        sa.Column("updated_at", sa.DateTime()),
        sa.UniqueConstraint(
            "company_id", "statement_type", "item_key", "period", "period_type", "source"
        ),
    )
    op.create_index(
        "ix_financial_items_lookup", "financial_items", ["company_id", "statement_type", "period"]
    )

    op.create_table(
        "financial_ratios",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id"), nullable=False),
        sa.Column("ratio_key", sa.String(64), nullable=False),
        sa.Column("ratio_label", sa.String(255)),
        sa.Column("period", sa.String(16), nullable=False),
        sa.Column("period_type", sa.String(8), nullable=False),
        sa.Column("value", sa.Float()),
        sa.Column("source", sa.String(32), nullable=False),
        sa.Column("updated_at", sa.DateTime()),
        sa.UniqueConstraint("company_id", "ratio_key", "period", "period_type", "source"),
    )
    op.create_index("ix_financial_ratios_lookup", "financial_ratios", ["company_id", "period"])

    op.create_table(
        "daily_prices",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id"), nullable=False),
        sa.Column("trade_date", sa.Date(), nullable=False),
        sa.Column("open", sa.Float()),
        sa.Column("high", sa.Float()),
        sa.Column("low", sa.Float()),
        sa.Column("close", sa.Float()),
        sa.Column("volume", sa.Float()),
        sa.Column("source", sa.String(32), nullable=False),
        sa.UniqueConstraint("company_id", "trade_date", "source"),
    )
    op.create_index("ix_daily_prices_trade_date", "daily_prices", ["trade_date"])

    op.create_table(
        "dividends",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id"), nullable=False),
        sa.Column("ex_date", sa.Date()),
        sa.Column("pay_date", sa.Date()),
        sa.Column("cash_amount", sa.Float()),
        sa.Column("stock_ratio", sa.Float()),
        sa.Column("dividend_type", sa.String(32)),
        sa.Column("source", sa.String(32), nullable=False),
        sa.UniqueConstraint("company_id", "ex_date", "dividend_type", "source"),
    )

    op.create_table(
        "derived_metrics",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id"), nullable=False),
        sa.Column("metric_key", sa.String(64), nullable=False),
        sa.Column("value", sa.Float()),
        sa.Column("as_of_date", sa.Date(), nullable=False),
        sa.Column("updated_at", sa.DateTime()),
        sa.UniqueConstraint("company_id", "metric_key", "as_of_date"),
    )
    op.create_index("ix_derived_metrics_as_of_date", "derived_metrics", ["as_of_date"])

    op.create_table(
        "scores",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id"), nullable=False),
        sa.Column("strategy", sa.String(32), nullable=False),
        sa.Column("total_score", sa.Float(), nullable=False),
        sa.Column("grade", sa.String(4), nullable=False),
        sa.Column("component_scores", sa.Text()),
        sa.Column("recommendation", sa.String(32)),
        sa.Column("fair_value", sa.Float()),
        sa.Column("fair_value_low", sa.Float()),
        sa.Column("fair_value_high", sa.Float()),
        sa.Column("current_price", sa.Float()),
        sa.Column("margin_of_safety", sa.Float()),
        sa.Column("as_of_date", sa.Date(), nullable=False),
        sa.Column("notes", sa.Text()),
        sa.Column("updated_at", sa.DateTime()),
        sa.UniqueConstraint("company_id", "strategy", "as_of_date"),
    )
    op.create_index("ix_scores_strategy", "scores", ["strategy"])
    op.create_index("ix_scores_as_of_date", "scores", ["as_of_date"])

    op.create_table(
        "ingestion_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("job_name", sa.String(64), nullable=False),
        sa.Column("source", sa.String(32)),
        sa.Column("symbol", sa.String(16)),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("message", sa.Text()),
        sa.Column("started_at", sa.DateTime()),
        sa.Column("finished_at", sa.DateTime()),
        sa.Column("success", sa.Boolean()),
    )


def downgrade() -> None:
    op.drop_table("ingestion_logs")
    op.drop_table("scores")
    op.drop_table("derived_metrics")
    op.drop_table("dividends")
    op.drop_table("daily_prices")
    op.drop_table("financial_ratios")
    op.drop_table("financial_items")
    op.drop_table("companies")
