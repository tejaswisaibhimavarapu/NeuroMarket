import re
from typing import Any


ACTION_VERBS = [
    "launch", "target", "test", "optimize", "schedule", "allocate", "focus",
    "create", "deploy", "leverage", "prioritize", "qualify", "reach", "track"
]


def eval_completeness(response_data: dict[str, Any], required_sections: list[str]) -> float:
    if not required_sections:
        return 100.0
    present_count = 0
    for section in required_sections:
        val = response_data.get(section)
        if val:
            if isinstance(val, list) and len(val) > 0:
                present_count += 1
            elif isinstance(val, str) and len(val.strip()) > 5:
                present_count += 1
            elif isinstance(val, (int, float, dict)):
                present_count += 1
    return round((present_count / len(required_sections)) * 100.0, 2)


def eval_factual_grounding(
    response_text: str,
    expected_terms: list[str],
    prohibited_terms: list[str],
) -> float:
    text_lower = response_text.lower()
    score = 100.0

    # Penalize prohibited/hallucinated terms heavily (e.g. invented metrics)
    for bad_term in prohibited_terms:
        if bad_term.lower() in text_lower:
            score -= 40.0

    # Reward expected grounded terms from context/docs
    if expected_terms:
        found = sum(1 for term in expected_terms if term.lower() in text_lower)
        grounding_ratio = found / len(expected_terms)
        score = min(score, score * (0.5 + 0.5 * grounding_ratio))

    return round(max(0.0, min(100.0, score)), 2)


def eval_citation_accuracy(
    citations: list[dict[str, Any]],
    expected_citations: list[str],
) -> float:
    if not expected_citations:
        return 100.0
    if not citations:
        return 0.0

    cited_docs = {c.get("document_name") for c in citations if isinstance(c, dict)}
    matched = sum(1 for exp in expected_citations if exp in cited_docs)
    return round((matched / len(expected_citations)) * 100.0, 2)


def eval_actionability(response_text: str) -> float:
    text_lower = response_text.lower()
    found_verbs = sum(1 for verb in ACTION_VERBS if re.search(rf"\b{verb}\b", text_lower))
    # At least 3 action verbs indicate actionable recommendations
    if found_verbs >= 3:
        return 100.0
    elif found_verbs >= 1:
        return 70.0
    return 40.0


def evaluate_test_case(test_case: dict[str, Any], output: dict[str, Any]) -> dict[str, Any]:
    full_text = ""
    for k, v in output.items():
        if isinstance(v, str):
            full_text += " " + v
        elif isinstance(v, list):
            full_text += " " + " ".join(str(item) for item in v)

    completeness_score = eval_completeness(
        output, test_case.get("required_sections", [])
    )
    grounding_score = eval_factual_grounding(
        full_text,
        test_case.get("expected_grounded_terms", []),
        test_case.get("prohibited_hallucinations", []),
    )
    citations_score = eval_citation_accuracy(
        output.get("citations", []),
        test_case.get("expected_citations", []),
    )
    actionability_score = eval_actionability(full_text)

    # Weighted overall score
    weights = {"grounding": 0.35, "completeness": 0.25, "citations": 0.20, "actionability": 0.20}
    overall = (
        grounding_score * weights["grounding"]
        + completeness_score * weights["completeness"]
        + citations_score * weights["citations"]
        + actionability_score * weights["actionability"]
    )

    passed = overall >= 75.0 and grounding_score >= 60.0

    return {
        "test_case_id": test_case["id"],
        "name": test_case["name"],
        "feature": test_case["feature"],
        "overall_score": round(overall, 2),
        "grounding_score": grounding_score,
        "completeness_score": completeness_score,
        "citations_score": citations_score,
        "actionability_score": actionability_score,
        "status": "PASS" if passed else "FAIL",
    }
