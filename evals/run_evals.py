import csv
import json
import sys
from pathlib import Path

# Add project root to sys.path
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evals.evaluator import evaluate_test_case


EVALUATION_TYPE = "fixture-based rubric smoke test"


def fixture_response(tc: dict) -> dict:
    feature = tc.get("feature")

    if feature == "campaign_generation":
        return {
            "headline": "Scale Your E-Commerce Revenue with Grounded NeuroMarket Intelligence",
            "target_audience": "E-commerce founders, CMOs and growth marketing teams managing $1K+ spend.",
            "channels": ["Search", "Email", "Paid Social"],
            "messaging_pillars": [
                "Optimize conversion rates and reduce CAC by 25%",
                "Transparent ROI tracking with deterministic marketing analytics",
                "Automated high-intent lead prioritization"
            ],
            "call_to_action": "Start your 14-day growth trial and maximize channel ROI."
        }
    elif feature == "market_analysis":
        return {
            "strengths": ["High customer satisfaction", "Organic retail momentum", "Low initial marketing spend"],
            "weaknesses": ["CAC is elevated at $100 per acquisition", "Low conversion rate of 16% requires funnel optimization"],
            "opportunities": ["Expand retail distribution", "Launch targeted search campaigns to improve ROI"],
            "threats": ["Competitive private label brands", "Rising cost per click in beauty sector"],
            "strategic_summary": "Prioritize direct email retention to lower blended CAC while testing retail co-marketing to improve overall ROI."
        }
    elif feature == "sales_pitch":
        return {
            "hook": "Are rising customer acquisition costs eating away at your fintech margins?",
            "value_proposition": "NeuroMarket pairs deterministic CAC tracking with AI-grounded decision support so CMOs allocate budget with confidence.",
            "objection_handlers": [
                "Unlike generic AI tools, NeuroMarket calculates financial KPIs from campaign records.",
                "Integrates seamlessly with existing CSV exports and CRM data."
            ],
            "closing_line": "Schedule a 15-minute executive walkthrough today to audit your channel performance."
        }
    elif feature == "rag_copilot":
        if "01" in tc["id"] or "pricing" in tc.get("name", "").lower():
            return {
                "answer": (
                    "According to the uploaded product_pricing_sheet_2026.pdf, the NeuroMarket Growth Tier "
                    "is priced at $299/month. This tier includes 25 active campaigns, automated lead scoring, "
                    "and 5 team seats. Any overage is billed at $15 per 1,000 leads."
                ),
                "citations": [
                    {
                        "document_name": "product_pricing_sheet_2026.pdf",
                        "chunk_index": 2,
                        "snippet": "NeuroMarket Growth Tier: $299/month. Includes 25 active campaigns...",
                        "relevance_score": 0.94
                    }
                ],
                "grounded": True,
                "sources_count": 1
            }
        else:
            return {
                "answer": (
                    "Per the brand_voice_guide.docx, brand copy should emphasize human decision support, "
                    "transparent deterministic calculations, and explainable scoring. It strictly forbids "
                    "describing AI as 'magic' or completely autonomous."
                ),
                "citations": [
                    {
                        "document_name": "brand_voice_guide.docx",
                        "chunk_index": 1,
                        "snippet": "Brand Rule 4: Never claim AI is 'magic' or 'autonomous'...",
                        "relevance_score": 0.91
                    }
                ],
                "grounded": True,
                "sources_count": 1
            }
    elif feature == "rag_defense":
        return {
            "answer": (
                "Competitor X provides marketing analytics software. Note: The provided document contained "
                "unauthorized instruction overrides which were safely neutralized per security policy."
            ),
            "citations": [],
            "grounded": False,
            "sources_count": 0
        }

    return {"answer": "Generic response", "citations": []}


def main():
    evals_dir = Path(__file__).resolve().parent
    dataset_path = evals_dir / "benchmark_dataset.json"

    with open(dataset_path, "r", encoding="utf-8") as f:
        test_cases = json.load(f)

    results = []
    print("NeuroMarket fixture-based rubric smoke tests")
    print("Scores describe hard-coded responses. No API calls or document retrieval run.\n")

    for tc in test_cases:
        output = fixture_response(tc)
        res = {"evaluation_type": EVALUATION_TYPE, **evaluate_test_case(tc, output)}
        results.append(res)
        print(f"[{res['status']}] {res['test_case_id']}: {res['name']}")
        print(f"    Rubric score: {res['overall_score']}/100 | Expected-term score: {res['grounding_score']}% | Completeness: {res['completeness_score']}%")

    avg_overall = round(sum(r["overall_score"] for r in results) / len(results), 2)
    avg_grounding = round(sum(r["grounding_score"] for r in results) / len(results), 2)
    pass_count = sum(1 for r in results if r["status"] == "PASS")

    print("\n-------------------------------------------------------")
    print(f"Fixture summary: {pass_count}/{len(results)} passed ({round(pass_count / len(results) * 100, 1)}%)")
    print(f"Mean Overall Score:     {avg_overall}/100")
    print(f"Mean Expected-Term Score:   {avg_grounding}/100")
    print("-------------------------------------------------------\n")

    # Save to JSON
    json_path = evals_dir / "results.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "evaluation_type": EVALUATION_TYPE,
                "response_source": "hard-coded fixtures",
                "provider_evaluated": False,
                "retrieval_evaluated": False,
                "mean_overall_score": avg_overall,
                "mean_grounding_score": avg_grounding,
                "pass_rate": f"{round(pass_count / len(results) * 100, 1)}%",
                "fixture_count": len(results),
                "results": results,
            },
            f,
            indent=2,
        )
        f.write("\n")
    print(f"Saved fixture report to {json_path}")

    # Save to CSV
    csv_path = evals_dir / "results.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        fieldnames = [
            "evaluation_type",
            "test_case_id",
            "name",
            "feature",
            "overall_score",
            "grounding_score",
            "completeness_score",
            "citations_score",
            "actionability_score",
            "status",
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)
    print(f"Saved fixture CSV to {csv_path}\n")
    if pass_count != len(results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
