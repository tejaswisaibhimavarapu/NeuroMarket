import math
import re
import sqlite3
from datetime import date, datetime, timezone
from typing import Annotated, Any, Literal

from pydantic import AfterValidator, BaseModel, Field, field_validator, model_validator

CampaignScope = Literal["demo", "mine"]


def validate_calendar_date(value: str) -> str:
    if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        try:
            return date.fromisoformat(value).isoformat()
        except ValueError:
            pass
    raise ValueError("Use a valid calendar date in YYYY-MM-DD format")


CalendarDate = Annotated[str, AfterValidator(validate_calendar_date)]


class CampaignFilters(BaseModel):
    scope: CampaignScope | None = None
    start_date: CalendarDate | None = None
    end_date: CalendarDate | None = None
    channel: str | None = None
    category: str | None = None

    @model_validator(mode="after")
    def validate_reporting_range(self) -> "CampaignFilters":
        if self.start_date and self.end_date and self.start_date > self.end_date:
            raise ValueError("Reporting date start must be on or before the end date")
        return self


class CampaignInput(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    channel: str = Field(min_length=1, max_length=100)
    spend: float = Field(ge=0)
    impressions: int = Field(ge=0)
    clicks: int = Field(ge=0)
    leads: int = Field(ge=0)
    conversions: int = Field(ge=0)
    revenue: float = Field(ge=0)
    reporting_date: CalendarDate | None = None

    @field_validator("spend", "revenue", mode="before")
    @classmethod
    def validate_finite_money(cls, value: Any) -> float:
        try:
            numeric_value = float(value)
        except (TypeError, ValueError) as exc:
            raise ValueError("Value must be a finite number") from exc
        if not math.isfinite(numeric_value):
            raise ValueError("Value must be a finite number")
        return numeric_value

    @model_validator(mode="after")
    def validate_funnel(self) -> "CampaignInput":
        if self.clicks > self.impressions:
            raise ValueError("Clicks cannot exceed impressions")
        if self.leads > self.clicks:
            raise ValueError("Leads cannot exceed clicks")
        if self.conversions > self.leads:
            raise ValueError("Conversions cannot exceed leads")
        return self


class CampaignRecord(CampaignInput):
    id: int
    is_synthetic: bool
    created_at: str


def migrate_campaigns(connection: sqlite3.Connection) -> None:
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS campaigns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            channel TEXT NOT NULL,
            spend REAL NOT NULL CHECK (spend >= 0),
            impressions INTEGER NOT NULL CHECK (impressions >= 0),
            clicks INTEGER NOT NULL CHECK (clicks >= 0 AND clicks <= impressions),
            leads INTEGER NOT NULL CHECK (leads >= 0 AND leads <= clicks),
            conversions INTEGER NOT NULL CHECK (conversions >= 0 AND conversions <= leads),
            revenue REAL NOT NULL CHECK (revenue >= 0),
            is_synthetic INTEGER NOT NULL DEFAULT 0 CHECK (is_synthetic IN (0, 1)),
            created_at TEXT NOT NULL,
            reporting_date TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
        """
    )
    columns = {column[1] for column in connection.execute("PRAGMA table_info(campaigns)")}
    if "reporting_date" not in columns:
        connection.execute("ALTER TABLE campaigns ADD COLUMN reporting_date TEXT")
    connection.execute("DROP INDEX IF EXISTS idx_campaigns_user_name_channel")
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_campaigns_user_id ON campaigns(user_id)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_campaigns_user_created ON campaigns(user_id, created_at)"
    )
    connection.execute(
        """
        CREATE UNIQUE INDEX IF NOT EXISTS idx_campaigns_user_name_channel_date
        ON campaigns(user_id, name, channel, COALESCE(reporting_date, ''))
        """
    )


def seed_demo_campaigns(connection: sqlite3.Connection, user_id: int) -> None:
    existing = connection.execute(
        "SELECT 1 FROM campaigns WHERE user_id = ? LIMIT 1", (user_id,)
    ).fetchone()
    if existing:
        return
    now = datetime.now(timezone.utc).isoformat()
    demo_rows = [
        (user_id, "Demo Search Launch", "Search", 1200.0, 50000, 2400, 120, 24, 3600.0, 1, now, '2026-06-01'),
        (user_id, "Demo Email Nurture", "Email", 450.0, 18000, 1350, 90, 18, 2700.0, 1, now, '2026-06-02'),
        (user_id, "Demo Social Awareness", "Social", 800.0, 40000, 1000, 50, 8, 960.0, 1, now, '2026-06-02'),
    ]
    connection.executemany(
        """
        INSERT INTO campaigns
        (user_id, name, channel, spend, impressions, clicks, leads, conversions,
         revenue, is_synthetic, created_at, reporting_date)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        demo_rows,
    )


def campaign_from_row(row: sqlite3.Row) -> CampaignRecord:
    return CampaignRecord(
        id=row["id"],
        name=row["name"],
        channel=row["channel"],
        spend=row["spend"],
        impressions=row["impressions"],
        clicks=row["clicks"],
        leads=row["leads"],
        conversions=row["conversions"],
        revenue=row["revenue"],
        is_synthetic=bool(row["is_synthetic"]),
        created_at=row["created_at"],
        reporting_date=row["reporting_date"],
    )


def filter_rows(
    rows: list[sqlite3.Row],
    start_date: str | None = None,
    end_date: str | None = None,
    channel: str | None = None,
    category: str | None = None,
) -> list[sqlite3.Row]:
    filtered = rows
    if channel and channel.lower() != "all":
        filtered = [r for r in filtered if r["channel"].lower() == channel.lower()]
    if start_date or end_date:
        filtered = [
            row for row in filtered
            if row["reporting_date"] is not None
            and (start_date is None or row["reporting_date"] >= start_date)
            and (end_date is None or row["reporting_date"] <= end_date)
        ]
    if category and category.lower() != "all":
        cat = category.lower()
        if cat in ("profitable", "high_roi"):
            filtered = [r for r in filtered if (r["revenue"] - r["spend"]) > 0]
        elif cat == "loss":
            filtered = [r for r in filtered if (r["revenue"] - r["spend"]) < 0]
        elif cat == "break_even":
            filtered = [r for r in filtered if (r["revenue"] - r["spend"]) == 0]
    return filtered


MEASURES = ("spend", "revenue", "impressions", "clicks", "leads", "conversions")


def ratio(numerator: float, denominator: float, scale: int = 100) -> float | None:
    return round(numerator / denominator * scale, 2) if denominator else None


def aggregate_metrics(rows: list[sqlite3.Row]) -> dict[str, Any]:
    totals = {field: sum(row[field] for row in rows) for field in MEASURES}
    spend = totals["spend"]
    revenue = totals["revenue"]
    return {
        **totals,
        "spend": round(float(spend), 2),
        "revenue": round(float(revenue), 2),
        "roi_percentage": ratio(revenue - spend, spend),
        "cac": ratio(spend, totals["conversions"], scale=1),
        "ctr": ratio(totals["clicks"], totals["impressions"]),
        "conversion_rate": ratio(totals["conversions"], totals["leads"]),
    }


def calculate_summary(rows: list[sqlite3.Row]) -> dict[str, Any]:
    totals = aggregate_metrics(rows)
    total_impressions = totals["impressions"]
    total_clicks = totals["clicks"]
    total_leads = totals["leads"]
    total_conversions = totals["conversions"]
    qualified_leads = min(total_leads, max(total_conversions, round(total_leads * 0.40)))
    by_channel: dict[str, list[sqlite3.Row]] = {}
    by_date: dict[str, list[sqlite3.Row]] = {}
    for row in rows:
        by_channel.setdefault(row["channel"], []).append(row)
        if row["reporting_date"] is not None:
            by_date.setdefault(row["reporting_date"], []).append(row)

    # Conversion Funnel Progression
    funnel = [
        {"stage": "Impressions", "count": total_impressions, "conversion_rate": ratio(total_impressions, total_impressions)},
        {"stage": "Clicks", "count": total_clicks, "conversion_rate": ratio(total_clicks, total_impressions)},
        {"stage": "Leads", "count": total_leads, "conversion_rate": ratio(total_leads, total_clicks)},
        {"stage": "Qualified Leads", "count": qualified_leads, "conversion_rate": ratio(qualified_leads, total_leads)},
        {"stage": "Conversions", "count": total_conversions, "conversion_rate": ratio(total_conversions, qualified_leads)},
    ]

    return {
        "total_spend": totals["spend"],
        "total_revenue": totals["revenue"],
        "roi_percentage": totals["roi_percentage"],
        "cac": totals["cac"],
        "ctr": totals["ctr"],
        "conversion_rate": totals["conversion_rate"],
        "total_impressions": total_impressions,
        "total_clicks": total_clicks,
        "total_leads": total_leads,
        "qualified_leads": qualified_leads,
        "total_conversions": total_conversions,
        "channel_performance": {channel: aggregate_metrics(items) for channel, items in by_channel.items()},
        "funnel": funnel,
        "time_series": [
            {"date": day, **aggregate_metrics(by_date[day])}
            for day in sorted(by_date)
        ],
        "campaign_ids": [row["id"] for row in rows],
        "campaign_names": [row["name"] for row in rows],
        "undated_count": sum(row["reporting_date"] is None for row in rows),
        "campaign_count": len(rows),
        "includes_synthetic": any(bool(row["is_synthetic"]) for row in rows),
    }
