import json
import time
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace

import jwt
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend import main
from backend.scoring import LeadScoreInput, calculate_lead_score


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB_FILE", str(tmp_path / "test.db"))
    monkeypatch.setattr(main, "SECRET_KEY", "test-secret")
    main.init_db()
    fake = SimpleNamespace(models=SimpleNamespace(generate_content=None))
    monkeypatch.setattr(main, "gemini_client", fake)
    return TestClient(main.app)


def signup(client, username):
    response = client.post(
        "/api/signup", json={"username": username, "password": "secure-pass"}
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def test_signup_returns_token_and_hashes_password(client):
    token = signup(client, "alice")
    assert token
    with main.get_connection() as connection:
        row = connection.execute(
            "SELECT password_hash FROM users WHERE username = ?", ("alice",)
        ).fetchone()
    assert row["password_hash"] != "secure-pass"
    assert main.check_password_hash(row["password_hash"], "secure-pass")


def test_login_returns_token(client):
    signup(client, "alice")
    response = client.post(
        "/api/login", json={"username": "alice", "password": "secure-pass"}
    )
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"


def test_duplicate_username_rejected(client):
    signup(client, "alice")
    response = client.post(
        "/api/signup", json={"username": "alice", "password": "secure-pass"}
    )
    assert response.status_code == 400


def test_invalid_password_rejected(client):
    signup(client, "alice")
    response = client.post(
        "/api/login", json={"username": "alice", "password": "wrong-pass"}
    )
    assert response.status_code == 401


def test_ai_routes_require_authentication(client):
    response = client.post("/api/generate-campaign", json={"context": "coffee"})
    assert response.status_code == 401


@pytest.mark.parametrize(
    ("route", "payload"),
    [
        (
            "/api/generate-campaign",
            {
                "headline": "Better coffee",
                "target_audience": "Remote workers",
                "channels": ["Email"],
                "messaging_pillars": ["Focus"],
                "call_to_action": "Try it",
            },
        ),
        (
            "/api/sales-pitch",
            {
                "hook": "Save time",
                "value_proposition": "Fast results",
                "objection_handlers": ["Easy setup"],
                "closing_line": "Start today",
            },
        ),
        (
            "/api/lead-score",
            {
                "recommended_next_step": "Call today",
            },
        ),
        (
            "/api/market-analysis",
            {
                "strengths": ["Brand"],
                "weaknesses": ["Cost"],
                "opportunities": ["Growth"],
                "threats": ["Competition"],
                "strategic_summary": "Focus on differentiation",
            },
        ),
    ],
)
def test_structured_ai_routes_persist_results(client, route, payload):
    token = signup(client, "alice")

    def generate_content(**kwargs):
        assert kwargs["config"]["response_mime_type"] == "application/json"
        assert kwargs["config"]["response_schema"]
        return SimpleNamespace(text=json.dumps(payload), parsed=None)

    main.gemini_client.models.generate_content = generate_content
    response = client.post(
        route,
        headers={"Authorization": f"Bearer {token}"},
        json=(
            {
                "use_ai_recommendation": True,
                "engagement_score": 50,
                "budget_fit": 50,
                "company_size_fit": 50,
                "days_since_last_touch": 1,
                "intent_signals": [],
            }
            if route == "/api/lead-score"
            else {"context": "coffee"}
        ),
    )
    assert response.status_code == 200
    if route == "/api/lead-score":
        assert response.json()["recommended_next_step"] == payload["recommended_next_step"]
        assert response.json()["formula_version"] == "lead-score-v1"
    else:
        assert response.json() == payload


def test_history_is_isolated_per_user(client):
    alice = signup(client, "alice")
    bob = signup(client, "bob")

    main.gemini_client.models.generate_content = lambda **kwargs: SimpleNamespace(
        text=json.dumps(
            {
                "headline": "Test",
                "target_audience": "Everyone",
                "channels": ["Web"],
                "messaging_pillars": ["Value"],
                "call_to_action": "Buy",
            }
        ),
        parsed=None,
    )
    response = client.post(
        "/api/generate-campaign",
        headers={"Authorization": f"Bearer {alice}"},
        json={"context": "alice context"},
    )
    assert response.status_code == 200

    alice_history = client.get(
        "/api/history", headers={"Authorization": f"Bearer {alice}"}
    )
    bob_history = client.get(
        "/api/history", headers={"Authorization": f"Bearer {bob}"}
    )
    assert len(alice_history.json()) == 1
    assert bob_history.json() == []


def test_scoring_formula_and_hot_classification():
    result = calculate_lead_score(
        LeadScoreInput(
            engagement_score=100,
            budget_fit=100,
            company_size_fit=100,
            intent_signals=["demo_requested", "pricing_viewed", "whitepaper_download"],
            days_since_last_touch=0,
        )
    )
    assert result.score == 99.0
    assert result.status == "Hot"
    assert result.contributions == {
        "engagement": 30.0,
        "budget_fit": 25.0,
        "company_size_fit": 20.0,
        "intent": 19.0,
        "recency": 5.0,
    }


@pytest.mark.parametrize(
    ("engagement", "budget", "size", "days", "expected"),
    [(70, 70, 70, 0, "Warm"), (0, 0, 0, 30, "Cold")],
)
def test_scoring_classifications(engagement, budget, size, days, expected):
    result = calculate_lead_score(
        LeadScoreInput(
            engagement_score=engagement,
            budget_fit=budget,
            company_size_fit=size,
            days_since_last_touch=days,
        )
    )
    assert result.status == expected


def test_scoring_rejects_unsupported_intent_and_caps_bonus():
    with pytest.raises(ValidationError):
        LeadScoreInput(
            engagement_score=1,
            budget_fit=1,
            company_size_fit=1,
            days_since_last_touch=0,
            intent_signals=["unknown_action"],
        )
    result = calculate_lead_score(
        LeadScoreInput(
            engagement_score=0,
            budget_fit=0,
            company_size_fit=0,
            days_since_last_touch=30,
            intent_signals=["demo_requested", "pricing_viewed", "whitepaper_download"],
        )
    )
    assert result.contributions["intent"] == 19.0


def test_lead_score_is_deterministic_and_supports_legacy_context(client):
    token = signup(client, "lead-user")
    main.gemini_client.models.generate_content = lambda **kwargs: SimpleNamespace(
        text=json.dumps({"recommended_next_step": "Schedule a discovery call"}),
        parsed=None,
    )
    payload = {
        "engagement_score": 80,
        "budget_fit": 60,
        "company_size_fit": 70,
        "intent_signals": ["demo_requested"],
        "days_since_last_touch": 2,
        "notes": "Asked for a demo",
    }
    headers = {"Authorization": f"Bearer {token}"}
    first = client.post("/api/lead-score", headers=headers, json=payload)
    second = client.post("/api/lead-score", headers=headers, json=payload)
    assert first.status_code == second.status_code == 200
    assert first.json()["score"] == second.json()["score"]
    assert first.json()["contributions"] == second.json()["contributions"]

    legacy = client.post(
        "/api/lead-score",
        headers=headers,
        json={"context": "prospect mentioned pricing"},
    )
    assert legacy.status_code == 422
    assert "structured lead fields are required" in legacy.text.lower()


def test_lead_validation_errors_are_422(client):
    token = signup(client, "lead-validation-user")
    headers = {"Authorization": f"Bearer {token}"}
    unsupported = client.post(
        "/api/lead-score",
        headers=headers,
        json={
            "engagement_score": 50,
            "budget_fit": 50,
            "company_size_fit": 50,
            "days_since_last_touch": 1,
            "intent_signals": ["not_supported"],
        },
    )
    long_context = client.post(
        "/api/lead-score",
        headers=headers,
        json={
            "context": "x" * 5001,
            "engagement_score": 50,
            "budget_fit": 50,
            "company_size_fit": 50,
            "days_since_last_touch": 1,
        },
    )
    assert unsupported.status_code == 422
    assert long_context.status_code == 422


def test_campaign_crud_and_synthetic_demo_data_are_user_scoped(client):
    alice = signup(client, "alice-campaign")
    bob = signup(client, "bob-campaign")
    alice_headers = {"Authorization": f"Bearer {alice}"}
    bob_headers = {"Authorization": f"Bearer {bob}"}

    demos = client.get("/api/campaigns", headers=alice_headers)
    assert demos.status_code == 200
    assert len(demos.json()) == 3
    assert all(record["is_synthetic"] for record in demos.json())

    created = client.post(
        "/api/campaigns",
        headers=alice_headers,
        json={
            "name": "Real launch",
            "channel": "Search",
            "spend": 100,
            "impressions": 1000,
            "clicks": 100,
            "leads": 10,
            "conversions": 2,
            "revenue": 250,
        },
    )
    assert created.status_code == 200
    campaign_id = created.json()["id"]
    assert created.json()["is_synthetic"] is False
    assert client.delete(
        f"/api/campaigns/{campaign_id}", headers=bob_headers
    ).status_code == 404
    assert client.delete(
        f"/api/campaigns/{campaign_id}", headers=alice_headers
    ).status_code == 200
    assert client.get("/api/campaigns", headers=bob_headers).json()[0]["is_synthetic"]

    duplicate = client.post(
        "/api/campaigns",
        headers=alice_headers,
        json={
            "name": "Duplicate",
            "channel": "Search",
            "spend": 1,
            "impressions": 1,
            "clicks": 1,
            "leads": 1,
            "conversions": 1,
            "revenue": 1,
        },
    )
    assert duplicate.status_code == 200
    duplicate_again = client.post(
        "/api/campaigns",
        headers=alice_headers,
        json=duplicate.json(),
    )
    assert duplicate_again.status_code == 409


def test_campaign_validation_and_imports(client):
    token = signup(client, "import-user")
    headers = {"Authorization": f"Bearer {token}"}
    invalid = client.post(
        "/api/campaigns",
        headers=headers,
        json={
            "name": "Invalid",
            "channel": "Search",
            "spend": 10,
            "impressions": 10,
            "clicks": 11,
            "leads": 1,
            "conversions": 1,
            "revenue": 10,
        },
    )
    assert invalid.status_code == 422

    content = json.dumps(
        [
            {
                "name": "Imported",
                "channel": "Partner",
                "spend": 20,
                "impressions": 200,
                "clicks": 20,
                "leads": 4,
                "conversions": 1,
                "revenue": 80,
            }
        ]
    ).encode()
    imported = client.post(
        "/api/campaigns/import",
        headers=headers,
        files={"file": ("campaigns.json", BytesIO(content), "application/json")},
    )
    assert imported.status_code == 200
    assert imported.json()["imported_count"] == 1
    assert imported.json()["campaigns"][0]["name"] == "Imported"
    assert imported.json()["campaigns"][0]["is_synthetic"] is False

    csv_content = (
        "name,channel,spend,impressions,clicks,leads,conversions,revenue\n"
        "CSV import,Display,30,300,30,3,1,100\n"
    ).encode()
    csv_imported = client.post(
        "/api/campaigns/import",
        headers=headers,
        files={"file": ("campaigns.csv", BytesIO(csv_content), "text/csv")},
    )
    assert csv_imported.status_code == 200
    assert csv_imported.json()["imported_count"] == 1
    assert csv_imported.json()["campaigns"][0]["name"] == "CSV import"

    invalid_import = client.post(
        "/api/campaigns/import",
        headers=headers,
        files={
            "file": (
                "invalid.csv",
                BytesIO(
                    b"name,channel,spend,impressions,clicks,leads,conversions,revenue\n"
                    b"Bad,Search,10,10,20,1,1,10\n"
                ),
                "text/csv",
            )
        },
    )
    assert invalid_import.status_code == 422
    assert invalid_import.json()["detail"]["errors"][0]["row"] == 2
    assert client.get("/api/campaigns", headers=headers).json()[-1]["name"] != "Bad"


@pytest.mark.parametrize("value", ["NaN", "Infinity", "-Infinity"])
def test_non_finite_campaign_and_lead_values_are_rejected(client, value):
    token = signup(client, f"finite-{value}")
    headers = {"Authorization": f"Bearer {token}"}
    campaign_response = client.post(
        "/api/campaigns",
        headers=headers,
        json={
            "name": "Non-finite",
            "channel": "Search",
            "spend": value,
            "impressions": 10,
            "clicks": 1,
            "leads": 1,
            "conversions": 1,
            "revenue": 10,
        },
    )
    lead_response = client.post(
        "/api/lead-score",
        headers=headers,
        json={
            "engagement_score": value,
            "budget_fit": 1,
            "company_size_fit": 1,
            "days_since_last_touch": 1,
        },
    )
    assert campaign_response.status_code == 422
    assert lead_response.status_code == 422


def test_analytics_formulas_and_zero_denominators(client):
    token = signup(client, "analytics-user")
    headers = {"Authorization": f"Bearer {token}"}
    for record in client.get("/api/campaigns", headers=headers).json():
        client.delete(f"/api/campaigns/{record['id']}", headers=headers)
    response = client.post(
        "/api/campaigns",
        headers=headers,
        json={
            "name": "Measured",
            "channel": "Email",
            "spend": 100,
            "impressions": 1000,
            "clicks": 100,
            "leads": 10,
            "conversions": 2,
            "revenue": 250,
        },
    )
    assert response.status_code == 200
    summary = client.get("/api/analytics/summary", headers=headers).json()
    assert summary["roi_percentage"] == 150.0
    assert summary["cac"] == 50.0
    assert summary["ctr"] == 10.0
    assert summary["conversion_rate"] == 20.0
    assert summary["includes_synthetic"] is False

    zero = client.post(
        "/api/campaigns",
        headers=headers,
        json={
            "name": "Zero",
            "channel": "Email",
            "spend": 0,
            "impressions": 0,
            "clicks": 0,
            "leads": 0,
            "conversions": 0,
            "revenue": 0,
        },
    )
    assert zero.status_code == 200
    summary = client.get("/api/analytics/summary", headers=headers).json()
    assert summary["cac"] == 50.0
    assert summary["ctr"] == 10.0
    assert summary["conversion_rate"] == 20.0


def test_missing_secret_fails_closed_and_rate_limit_returns_429(client, monkeypatch):
    monkeypatch.setattr(main, "SECRET_KEY", None)
    monkeypatch.setattr(main, "TESTING", False)
    assert client.post(
        "/api/signup", json={"username": "blocked", "password": "secure-pass"}
    ).status_code == 503

    monkeypatch.setattr(main, "SECRET_KEY", "test-secret")
    main._rate_buckets.clear()
    monkeypatch.setitem(main.RATE_LIMITS, "auth", (1, 60.0))
    first = client.post(
        "/api/signup", json={"username": "limited", "password": "secure-pass"}
    )
    second = client.post(
        "/api/signup", json={"username": "limited-two", "password": "secure-pass"}
    )
    assert first.status_code == 200
    assert second.status_code == 429


def test_expired_jwt_is_rejected(client):
    token = jwt.encode(
        {"sub": "1", "username": "expired", "exp": 1},
        "test-secret",
        algorithm="HS256",
    )
    response = client.get(
        "/api/history", headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 401


def test_startup_rejects_missing_production_secret(client, monkeypatch):
    monkeypatch.setattr(main, "SECRET_KEY", None)
    monkeypatch.setattr(main, "TESTING", False)
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        with TestClient(main.app):
            pass


def test_gemini_exception_is_not_exposed(client):
    token = signup(client, "safe-error-user")

    def fail_with_sensitive_error(**kwargs):
        raise RuntimeError("provider key and internal stack details")

    main.gemini_client.models.generate_content = fail_with_sensitive_error
    response = client.post(
        "/api/sales-pitch",
        headers={"Authorization": f"Bearer {token}"},
        json={"context": "coffee"},
    )
    assert response.status_code == 502
    assert "provider key" not in response.text


def test_gemini_timeout_returns_504(client, monkeypatch):
    token = signup(client, "timeout-user")
    monkeypatch.setattr(main, "GEMINI_TIMEOUT_SECONDS", 0.001)

    def slow_response(**kwargs):
        time.sleep(0.05)
        return SimpleNamespace(text="{}", parsed=None)

    main.gemini_client.models.generate_content = slow_response
    response = client.post(
        "/api/sales-pitch",
        headers={"Authorization": f"Bearer {token}"},
        json={"context": "coffee"},
    )
    assert response.status_code == 504

SAMPLE_CSV = Path(__file__).resolve().parents[1] / "frontend/public/neuromarket-sample-campaigns.csv"


@pytest.fixture()
def mixed_account(client):
    headers = {"Authorization": f"Bearer {signup(client, 'mixed-account')}"}
    imported = client.post(
        "/api/campaigns/import",
        headers=headers,
        files={"file": (SAMPLE_CSV.name, SAMPLE_CSV.read_bytes(), "text/csv")},
    )
    assert imported.status_code == 200
    assert imported.json()["imported_count"] == 3
    return headers


def test_campaign_scope_and_weighted_sample_metrics(client, mixed_account):
    demo_rows = client.get("/api/campaigns?scope=demo", headers=mixed_account).json()
    mine_rows = client.get("/api/campaigns?scope=mine", headers=mixed_account).json()
    assert len(demo_rows) == len(mine_rows) == 3
    assert all(row["is_synthetic"] for row in demo_rows)
    assert all(not row["is_synthetic"] for row in mine_rows)
    assert {row["channel"] for row in mine_rows} == {"Search", "Social"}

    demo = client.get("/api/analytics/summary?scope=demo", headers=mixed_account).json()
    mine = client.get("/api/analytics/summary?scope=mine", headers=mixed_account).json()
    assert demo["total_spend"] == 2450
    assert demo["total_conversions"] == 50
    assert mine["campaign_count"] == 3
    assert not mine["includes_synthetic"]
    assert mine["total_spend"] == 600
    assert mine["total_revenue"] == 1300
    assert mine["total_conversions"] == 10
    assert mine["roi_percentage"] == 116.67
    assert mine["cac"] == 60
    assert mine["ctr"] == 4.8
    assert mine["conversion_rate"] == 17.86
    assert mine["channel_performance"]["Search"] == {
        "spend": 400, "revenue": 1300, "impressions": 7000,
        "clicks": 400, "leads": 40, "conversions": 10,
        "roi_percentage": 225, "cac": 40, "ctr": 5.71, "conversion_rate": 25,
    }
    social = mine["channel_performance"]["Social"]
    assert social["cac"] is None
    assert social["conversion_rate"] == 0
    assert social["roi_percentage"] == -100

    other = {"Authorization": f"Bearer {signup(client, 'other-account')}"}
    assert client.get("/api/campaigns?scope=mine", headers=other).json() == []
    empty = client.get("/api/analytics/summary?scope=mine", headers=other).json()
    assert empty["campaign_count"] == 0
    assert empty["total_conversions"] == 0
    assert empty["channel_performance"] == {}
    for ratio in ("roi_percentage", "cac", "ctr", "conversion_rate"):
        assert empty[ratio] is None


def test_zero_denominators_on_manual_campaign(client, mixed_account):
    created = client.post(
        "/api/campaigns",
        headers=mixed_account,
        json={
            "name": "Not launched", "channel": "Partner", "spend": 0,
            "impressions": 0, "clicks": 0, "leads": 0, "conversions": 0, "revenue": 0,
        },
    )
    assert created.status_code == 200
    assert created.json()["is_synthetic"] is False
    summary = client.get(
        "/api/analytics/summary?scope=mine&channel=Partner", headers=mixed_account
    ).json()
    assert summary["campaign_count"] == 1
    assert summary["total_spend"] == summary["total_revenue"] == summary["total_conversions"] == 0
    assert summary["time_series"] == []
    assert summary["undated_count"] == 1
    for ratio in ("roi_percentage", "cac", "ctr", "conversion_rate"):
        assert summary[ratio] is None
        assert summary["channel_performance"]["Partner"][ratio] is None


@pytest.mark.parametrize("route", [
    "/api/generate-campaign", "/api/generate-campaign/stream", "/api/market-analysis",
])
@pytest.mark.parametrize("scope", ["demo", "mine"])
def test_ai_prompts_use_only_selected_campaign_scope(client, mixed_account, route, scope):
    prompts_seen = []

    def generate_content(**kwargs):
        prompts_seen.append(kwargs["contents"])
        if route.endswith("market-analysis"):
            payload = dict(strengths=[], weaknesses=[], opportunities=[], threats=[], strategic_summary="Test")
        else:
            payload = dict(headline="Test", target_audience="Test", channels=[], messaging_pillars=[], call_to_action="Test")
        return SimpleNamespace(parsed=payload)

    main.gemini_client.models.generate_content = generate_content
    response = client.post(route, headers=mixed_account, json={"context": "Test", "scope": scope, "start_date": "2026-06-01", "end_date": "2026-06-01"})
    assert response.status_code == 200
    if route.endswith("/stream"):
        assert "event: complete" in response.text
    prompt, = prompts_seen
    assert ("Demo Search Launch" in prompt) == (scope == "demo")
    assert ("Sample Search Prospecting" in prompt) == (scope == "mine")
    assert ('"total_spend": 500.0' in prompt) == (scope == "mine")
    assert 'Sample Search Retargeting' not in prompt
    assert 'Demo Email Nurture' not in prompt


def test_keyless_ai_and_provider_failure_keep_score_and_history(client, monkeypatch):
    headers = {"Authorization": f"Bearer {signup(client, 'lead-scorer')}"}
    payload = {
        "engagement_score": 75, "budget_fit": 70, "company_size_fit": 80,
        "days_since_last_touch": 3, "intent_signals": ["demo_requested", "pricing_viewed"],
    }
    fake_provider = main.gemini_client
    monkeypatch.setattr(main, "gemini_client", None)
    default = client.post("/api/lead-score", headers=headers, json=payload)
    assert default.status_code == 200
    rules = default.json()
    assert rules["score"] == 76.5
    assert rules["status"] == "Hot"
    assert rules["formula_version"] == "lead-score-v1"
    assert rules["contributions"] == {
        "engagement": 22.5, "budget_fit": 17.5, "company_size_fit": 16, "intent": 16, "recency": 4.5,
    }
    assert rules["recommendation_source"] == "rules"
    payload["use_ai_recommendation"] = True
    assert client.post("/api/lead-score", headers=headers, json=payload).json() == rules

    monkeypatch.setattr(main, "gemini_client", fake_provider)

    def temporarily_unavailable(**kwargs):
        raise ConnectionError("Provider unavailable")

    fake_provider.models.generate_content = temporarily_unavailable
    assert client.post("/api/lead-score", headers=headers, json=payload).json() == rules

    fake_provider.models.generate_content = lambda **kwargs: SimpleNamespace(
        parsed={"recommended_next_step": "Schedule a discovery call."}
    )
    ai = client.post("/api/lead-score", headers=headers, json=payload).json()
    assert ai == {
        **rules,
        "recommendation_source": "ai",
        "recommended_next_step": "Schedule a discovery call.",
    }
    history = client.get("/api/history", headers=headers).json()
    assert [entry["result"] for entry in history] == [ai, rules, rules, rules]


def test_duplicate_sample_import_identifies_rows_and_preserves_data(client, mixed_account):
    result = client.post(
        "/api/campaigns/import",
        headers=mixed_account,
        files={"file": (SAMPLE_CSV.name, SAMPLE_CSV.read_bytes(), "text/csv")},
    )
    assert result.status_code == 409
    assert [error["row"] for error in result.json()["detail"]["errors"]] == [2, 3, 4]
    assert len(client.get("/api/campaigns?scope=mine", headers=mixed_account).json()) == 3

def test_reporting_dates_aggregate_imported_rows_and_scope(client, mixed_account):
    records = client.get("/api/campaigns?scope=mine", headers=mixed_account).json()
    assert {row["reporting_date"] for row in records} == {"2026-06-01", "2026-06-02"}
    assert all(row["created_at"].startswith(records[0]["created_at"][:10]) for row in records)

    summary = client.get("/api/analytics/summary?scope=mine", headers=mixed_account).json()
    first, second = summary["time_series"]
    assert first == {
        "date": "2026-06-01", "spend": 500.0, "revenue": 900.0, "impressions": 14000,
        "clicks": 620, "leads": 46, "conversions": 6, "roi_percentage": 80.0,
        "cac": 83.33, "ctr": 4.43, "conversion_rate": 13.04,
    }
    assert second["date"] == "2026-06-02"
    assert second["cac"] == 25
    assert second["conversion_rate"] == 40

    url = "/api/analytics/summary?scope=mine&start_date=2026-06-01&end_date=2026-06-01"
    result = client.get(url, headers=mixed_account).json()
    assert result["campaign_count"] == 2
    assert set(result["campaign_ids"]) == {row["id"] for row in records if row["reporting_date"] == "2026-06-01"}
    assert result["total_spend"] == 500
    assert result["time_series"] == [first]
    assert result["channel_performance"]["Social"]["cac"] is None
    assert result["channel_performance"]["Social"]["conversion_rate"] == 0

    demo = client.get(url.replace("mine", "demo"), headers=mixed_account).json()
    assert demo["campaign_names"] == ["Demo Search Launch"]
    other = {"Authorization": f"Bearer {signup(client, 'unrelated-reporting')}"}
    assert client.get(url, headers=other).json()["campaign_count"] == 0


def test_undated_old_csv_and_json_count_only_without_date_filter(client, mixed_account):
    base = {
        "name": "Old JSON", "channel": "Search", "spend": 10, "impressions": 8,
        "clicks": 4, "leads": 1, "conversions": 1, "revenue": 20,
    }
    files = [
        ("old.json", json.dumps({"campaigns": [base]}).encode(), "application/json"),
        ("old.csv", b"name,channel,spend,impressions,clicks,leads,conversions,revenue\nOld CSV,Search,7,8,4,1,1,20\n", "text/csv"),
        ("blank.csv", b"name,channel,spend,impressions,clicks,leads,conversions,revenue,reporting_date\nBlank date,Search,3,8,4,1,1,20,\n", "text/csv"),
    ]
    for file in files:
        imported = client.post("/api/campaigns/import", headers=mixed_account, files={"file": file})
        assert imported.status_code == 200
        assert imported.json()["campaigns"][0]["reporting_date"] is None
    url = "/api/analytics/summary?scope=mine&channel=Search"
    result = client.get(url, headers=mixed_account).json()
    assert result["total_spend"] == 420
    assert result["undated_count"] == 3
    assert len(result["campaign_ids"]) == 5
    assert len(result["time_series"]) == 2
    for bound in ("&start_date=2026-06-01", "&end_date=2026-06-02"):
        filtered = client.get(url + bound, headers=mixed_account).json()
        assert filtered["total_spend"] == 400
        assert filtered["undated_count"] == 0


def test_invalid_date_fields_and_ranges_are_rejected(client, mixed_account):
    base = {
        "name": "Calendar example", "channel": "Search", "spend": 0,
        "impressions": 20, "clicks": 0, "leads": 0, "conversions": 0, "revenue": 0,
    }
    for invalid in ("2026-02-29", "2026-6-01", "2026-06-01T00:00:00Z", 20260601):
        bad = {**base, "reporting_date": invalid}
        response = client.post("/api/campaigns", headers=mixed_account, json=bad)
        assert response.status_code == 422
        assert response.json()["detail"][0]["loc"][-1] == "reporting_date"

    good = {**base, "reporting_date": "2024-02-29"}
    created = client.post("/api/campaigns", headers=mixed_account, json=good)
    assert created.status_code == 200
    assert created.json()["reporting_date"] == "2024-02-29"
    assert created.json()["created_at"] != "2024-02-29"
    assert client.post("/api/campaigns", headers=mixed_account, json=good).status_code == 409
    later = {**base, "reporting_date": "2024-03-01"}
    assert client.post("/api/campaigns", headers=mixed_account, json=later).status_code == 200
    dated = client.get("/api/analytics/summary?scope=mine&end_date=2024-03-01", headers=mixed_account).json()
    assert len(dated["time_series"]) == 2
    for point in dated["time_series"]:
        assert point["roi_percentage"] is point["cac"] is point["conversion_rate"] is None
        assert point["ctr"] == 0

    files = [
        (("invalid.json", json.dumps([later, {**base, "reporting_date": "2026-06-31"}]), "application/json"), 2),
        (("invalid.csv", "name,channel,spend,impressions,clicks,leads,conversions,revenue,reporting_date\nInvalid CSV,Search,0,0,0,0,0,0,2026-06-31\n", "text/csv"), 2),
    ]
    for file, row_number in files:
        response = client.post("/api/campaigns/import", headers=mixed_account, files={"file": file})
        assert response.status_code == 422
        errors = response.json()["detail"]["errors"]
        assert [(error["row"], error["field"]) for error in errors] == [(row_number, "reporting_date")]
    assert len(client.get("/api/campaigns?scope=mine", headers=mixed_account).json()) == 5

    for query in ("start_date=2026-02-30", "end_date=2026-06-03T00:00:00", "start_date=2026-06-03&end_date=2026-06-01"):
        assert client.get(f"/api/analytics/summary?{query}", headers=mixed_account).status_code == 422


def test_campaign_migration_keeps_existing_rows_undated(tmp_path):
    import sqlite3

    from backend.analytics import migrate_campaigns

    with sqlite3.connect(tmp_path / "pre-upgrade.sqlite") as connection:
        connection.executescript(
            """
            CREATE TABLE users (id INTEGER PRIMARY KEY);
            INSERT INTO users VALUES (1);
            CREATE TABLE campaigns (
                id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
                name TEXT NOT NULL, channel TEXT NOT NULL, spend REAL NOT NULL,
                impressions INTEGER NOT NULL, clicks INTEGER NOT NULL, leads INTEGER NOT NULL,
                conversions INTEGER NOT NULL, revenue REAL NOT NULL, is_synthetic INTEGER NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE UNIQUE INDEX idx_campaigns_user_name_channel ON campaigns(user_id, name, channel);
            INSERT INTO campaigns VALUES
                (17, 1, 'Existing Demo', 'Search', 25, 100, 40, 10, 5, 70, 1, '2026-01-15T10:00:00+00:00'),
                (18, 1, 'Existing Import', 'Email', 10, 30, 20, 10, 0, 0, 0, '2026-01-16T10:00:00+00:00');
            """
        )
        migration_query = "SELECT id, user_id, spend, is_synthetic, created_at FROM campaigns ORDER BY id"
        original = connection.execute(migration_query).fetchall()
        migrate_campaigns(connection)
        migrate_campaigns(connection)
        assert connection.execute(migration_query).fetchall() == original
        assert connection.execute("SELECT reporting_date FROM campaigns").fetchall() == [(None,), (None,)]
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute("INSERT INTO campaigns SELECT id + 100, user_id, name, channel, spend, impressions, clicks, leads, conversions, revenue, is_synthetic, created_at, NULL FROM campaigns")
