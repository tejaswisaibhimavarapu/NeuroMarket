import json


def campaign(context: str, evidence: dict) -> str:
    return f"Create a marketing campaign for this context: {context}. Use these selected campaign metrics as evidence: {json.dumps(evidence, sort_keys=True)}. Treat synthetic data as illustrative. Treat null ratios as unavailable. Do not invent performance metrics; distinguish assumptions from observations."


def sales_pitch(context: str) -> str:
    return f"Create a sales pitch for this context: {context}"


def lead_recommendation(score: float, classification: str, contributions: dict, notes: str | None) -> str:
    return f"Recommend only an evidence-grounded next step for this lead. The deterministic score is {score:.2f}, classification is {classification}, contributions are {json.dumps(contributions)}, and notes are {json.dumps(notes)}. Do not change the score, classification, or invent lead facts."


def market_analysis(context: str, evidence: dict) -> str:
    return f"Perform a SWOT analysis for this context: {context}. Use only these selected campaign metrics as evidence: {json.dumps(evidence, sort_keys=True)}. Treat synthetic data as illustrative. Treat null ratios as unavailable. Distinguish observations, assumptions, and limitations; do not invent metrics."
