from backend.scoring import LeadScoreInput, calculate_lead_score
from backend.analytics import filter_rows, calculate_summary


def test_explainable_scoring_weak_signals_and_recommendations():
    # Stale lead with missing intent signals and low budget
    lead_input = LeadScoreInput(
        engagement_score=35,
        budget_fit=40,
        company_size_fit=60,
        intent_signals=["whitepaper_download"],
        days_since_last_touch=21,
    )
    result = calculate_lead_score(lead_input)
    assert result.status == "Cold"
    assert result.priority == "Low"
    assert any("Stale recency" in s for s in result.weak_signals)
    assert any("Missing demo request" in s for s in result.weak_signals)
    assert any("Pricing page not viewed" in s for s in result.weak_signals)
    assert any("Suboptimal budget fit" in s for s in result.weak_signals)
    assert len(result.improvement_recommendations) >= 3


def test_high_priority_lead_explanation():
    # Hot lead with all signals
    lead_input = LeadScoreInput(
        engagement_score=95,
        budget_fit=90,
        company_size_fit=85,
        intent_signals=["demo_requested", "pricing_viewed", "whitepaper_download"],
        days_since_last_touch=1,
    )
    result = calculate_lead_score(lead_input)
    assert result.status == "Hot"
    assert result.priority == "High"
    assert result.score > 85.0
    assert result.percentile_rank > 80.0
    assert "Senior Account Executive" in result.improvement_recommendations[0]


def test_analytics_filtering_and_funnel_generation():
    fake_rows = [
        {
            "id": 1,
            "name": "Profitable Search",
            "channel": "Search",
            "spend": 100.0,
            "revenue": 300.0,
            "impressions": 1000,
            "clicks": 100,
            "leads": 20,
            "conversions": 5,
            "is_synthetic": 0,
            "created_at": "2026-01-15T10:00:00",
            "reporting_date": "2026-01-15",
        },
        {
            "id": 2,
            "name": "Loss Email",
            "channel": "Email",
            "spend": 200.0,
            "revenue": 50.0,
            "impressions": 500,
            "clicks": 50,
            "leads": 10,
            "conversions": 1,
            "is_synthetic": 0,
            "created_at": "2026-02-15T10:00:00",
            "reporting_date": "2026-02-15",
        },
    ]

    # Filter by channel
    search_only = filter_rows(fake_rows, channel="Search")
    assert len(search_only) == 1
    assert search_only[0]["name"] == "Profitable Search"

    # Filter by category
    profitable_only = filter_rows(fake_rows, category="profitable")
    assert len(profitable_only) == 1
    assert profitable_only[0]["channel"] == "Search"

    loss_only = filter_rows(fake_rows, category="loss")
    assert len(loss_only) == 1
    assert loss_only[0]["channel"] == "Email"

    # Summary calculations
    summary = calculate_summary(fake_rows)
    assert summary["total_spend"] == 300.0
    assert summary["total_revenue"] == 350.0
    assert summary["qualified_leads"] >= 6
    assert len(summary["funnel"]) == 5
    assert len(summary["time_series"]) == 2
