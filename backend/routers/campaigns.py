import csv
import io
import json
import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import ValidationError

from .. import config, db
from ..analytics import CampaignInput, CampaignRecord, CampaignScope, campaign_from_row
from ..rate_limit import rate_limit
from ..schemas import CampaignImportResponse
from ..security import get_current_user

router = APIRouter()


@router.post("/api/campaigns", response_model=CampaignRecord, dependencies=[Depends(rate_limit("write"))])
def create_campaign(campaign_input: CampaignInput, user: Annotated[dict, Depends(get_current_user)]) -> CampaignRecord:
    try:
        with db._db_lock, db.get_connection() as connection:
            cursor = connection.execute(
                """INSERT INTO campaigns
                (user_id, name, channel, spend, impressions, clicks, leads, conversions, revenue, is_synthetic, created_at, reporting_date)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)""",
                (user["id"], campaign_input.name, campaign_input.channel, campaign_input.spend, campaign_input.impressions, campaign_input.clicks, campaign_input.leads, campaign_input.conversions, campaign_input.revenue, db.utc_now(), campaign_input.reporting_date),
            )
            row = connection.execute("SELECT * FROM campaigns WHERE id = ?", (cursor.lastrowid,)).fetchone()
    except sqlite3.IntegrityError as exc:
        raise HTTPException(status_code=409, detail="A campaign with this name, channel, and reporting date already exists") from exc
    return campaign_from_row(row)


@router.get("/api/campaigns", response_model=list[CampaignRecord])
def list_campaigns(
    user: Annotated[dict, Depends(get_current_user)],
    limit: int = 100,
    offset: int = 0,
    scope: CampaignScope | None = None,
) -> list[CampaignRecord]:
    if limit < 1 or limit > 1000 or offset < 0:
        raise HTTPException(status_code=422, detail="limit must be between 1 and 1000 and offset must be non-negative")
    return [campaign_from_row(row) for row in db.get_campaign_rows(user["id"], scope, limit, offset)]


@router.post("/api/campaigns/import", response_model=CampaignImportResponse, dependencies=[Depends(rate_limit("write"))])
async def import_campaigns(file: UploadFile = File(...), user: Annotated[dict, Depends(get_current_user)] = None) -> CampaignImportResponse:
    content = await file.read(config.MAX_IMPORT_BYTES + 1)
    if len(content) > config.MAX_IMPORT_BYTES:
        raise HTTPException(status_code=413, detail="Import file is too large")
    errors = []
    try:
        filename = (file.filename or "").lower()
        if filename.endswith(".csv") or file.content_type == "text/csv":
            records = list(csv.DictReader(io.StringIO(content.decode("utf-8-sig"))))
            for record in records:
                if record.get("reporting_date") == "":
                    record["reporting_date"] = None
        else:
            payload = json.loads(content.decode("utf-8"))
            records = payload if isinstance(payload, list) else payload["campaigns"]
        if not isinstance(records, list) or not records:
            raise ValueError
        if len(records) > config.MAX_IMPORT_ROWS:
            raise ValueError
        validated = []
        first_row = 2 if filename.endswith(".csv") or file.content_type == "text/csv" else 1
        for row_number, record in enumerate(records, start=first_row):
            try:
                validated.append(CampaignInput.model_validate(record))
            except ValidationError as exc:
                for error in exc.errors():
                    location = error.get("loc") or ("record",)
                    errors.append({"row": row_number, "field": str(location[-1]), "message": error.get("msg", "Invalid value")})
    except (UnicodeDecodeError, KeyError, TypeError, ValueError, json.JSONDecodeError):
        errors.append({"row": 1, "field": "file", "message": "Invalid file format"})
        validated = []
    if errors:
        raise HTTPException(status_code=422, detail={"message": "Invalid campaign import", "errors": errors})
    keys = [(record.name, record.channel, record.reporting_date) for record in validated]
    with db._db_lock, db.get_connection() as connection:
        existing = {(row["name"], row["channel"], row["reporting_date"]) for row in connection.execute("SELECT name, channel, reporting_date FROM campaigns WHERE user_id = ?", (user["id"],)).fetchall()}
        seen = existing.copy()
        for row_number, key in enumerate(keys, start=first_row):
            if key in seen:
                errors.append({
                    "row": row_number,
                    "field": "name and channel",
                    "message": "Duplicate campaign name, channel, and reporting date",
                })
            seen.add(key)
        if errors:
            raise HTTPException(
                status_code=409, detail={"message": "Invalid campaign import", "errors": errors}
            )
        for record in validated:
            connection.execute(
                """INSERT INTO campaigns
                (user_id, name, channel, spend, impressions, clicks, leads, conversions, revenue, is_synthetic, created_at, reporting_date)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)""",
                (user["id"], record.name, record.channel, record.spend, record.impressions, record.clicks, record.leads, record.conversions, record.revenue, db.utc_now(), record.reporting_date),
            )
        rows = connection.execute("SELECT * FROM campaigns WHERE user_id = ? ORDER BY id DESC LIMIT ?", (user["id"], len(validated))).fetchall()
    return CampaignImportResponse(imported_count=len(validated), campaigns=[campaign_from_row(row) for row in rows])


@router.delete("/api/campaigns/{campaign_id}", dependencies=[Depends(rate_limit("write"))])
def delete_campaign(campaign_id: int, user: Annotated[dict, Depends(get_current_user)]) -> dict[str, str]:
    with db._db_lock, db.get_connection() as connection:
        cursor = connection.execute("DELETE FROM campaigns WHERE id = ? AND user_id = ?", (campaign_id, user["id"]))
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return {"message": "Campaign deleted"}
