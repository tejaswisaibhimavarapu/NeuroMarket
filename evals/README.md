# Fixture-based rubric smoke tests

Run from the repository root:

```sh
python evals/run_evals.py
```

The script passes six hard-coded responses through a heuristic rubric and rewrites [results.json](results.json) and [results.csv](results.csv). It runs offline without a Gemini key. The scenarios cover campaign, market, sales, and document-answer fixture formats.

| Dimension | Weight | What the smoke test checks |
| --- | ---: | --- |
| Expected terms | 35% | Expected and prohibited strings in the fixture response |
| Completeness | 25% | Required sections with substantive values |
| Citation names | 20% | Expected filenames present in fixture citations |
| Actionability | 20% | Selected action verbs |

A fixture passes with an overall score of at least 75 and an expected-term score of at least 60. The report field `grounding_score` means the expected-term score. The evaluator reads stored strings and supplied citation names. Live Gemini calls, retrieval ranking, factual accuracy, citation faithfulness, and prompt-injection resistance require separate evaluation. The six smoke tests measure the fixture rubric.

The pytest suite separately exercises real local Chroma retrieval and account isolation, plus controlled Gemini adapter responses and unavailable-provider behavior. Those are functional tests. Live Gemini remains unverified in the keyless release workflow.
