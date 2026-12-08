# NeuroMarket

NeuroMarket is a local campaign performance and lead prioritization tool for marketing and product analysts. Compare channel economics over a reporting period, then inspect the rules behind a lead?s priority. The core demo runs on **FastAPI, React/Vite, and SQLite** without a Gemini key.

![NeuroMarket campaign dashboard showing Search and Social for June 1?2, 2026](docs/campaign-dashboard.png)

## Run the keyless demo

Use Python 3.10?3.12 and Node.js 22. Create a local `.env` from [.env.example](.env.example), set `SECRET_KEY` to a long random value, and leave `GEMINI_API_KEY` empty.

From the repository root:

```sh
python -m pip install -r requirements.txt
python -m uvicorn backend.main:app --port 8000
```

In a second terminal:

```sh
cd frontend
npm ci
npm run start -- --port 5173 --strictPort
```

1. Open `http://localhost:5173` and create a local account. **Demo** opens with three synthetic campaigns.
2. Click **Import sample CSV**, or download and upload the [sample fixture](frontend/public/neuromarket-sample-campaigns.csv). Import switches the dashboard to **My campaigns**.
3. Set **Reporting date from** to `2026-06-01` and **Reporting date to** to `2026-06-02`. Compare Search and Social under **Channel comparison**. Open **Funnel, trends, and campaign comparison** to see the two reporting dates.
4. Open **Lead prioritization** and choose **Score lead** with the defaults. The result is **76.50 / 100**, **Hot**, with its contribution breakdown, the `lead-score-v1` formula label, and a rules-based next step. Saved scores are available in **Generation History**.

## Decision example for June 1?2, 2026

| Channel | Spend | Revenue | Impressions | Clicks | Leads | Conversions | ROI | CAC | CTR | Lead-to-conversion |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Search | $400 | $1,300 | 7,000 | 400 | 40 | 10 | 225% | $40 | 5.71% | 25% |
| Social | $200 | $0 | 8,000 | 320 | 16 | 0 | ?100% | Unavailable | 4% | 0% |
| Overall | $600 | $1,300 | 15,000 | 720 | 56 | 10 | 116.67% | $60 | 4.8% | 17.86% |

For an acquisition test, put the next small budget into Search and investigate Social conversion tracking and its landing page before increasing spend. Search CAC is **($300 + $100) ? (6 + 4) = $40**. Social spent **$200** and logged **zero conversions**, so CAC has a zero denominator. Its **0%** lead-to-conversion rate is measured from **0 ? 16**.

All three rows arrive in one upload. The June 1 trend point combines Search prospecting and Social awareness (**$500 spend**, **$900 revenue**, **6 conversions**, **$83.33 CAC**). June 2 contains Search retargeting (**$100 spend**, **$400 revenue**, **4 conversions**, **$25 CAC**). Filter to June 1 alone to compare Search CAC of **$50** with Social?s unavailable CAC.

### KPI definitions

| KPI | Calculation |
| --- | --- |
| Spend, revenue, conversions | Sum over the matching campaign records |
| ROI | (Revenue ? spend) ? spend ? 100 |
| CAC | Spend ? conversions |
| CTR | Clicks ? impressions ? 100 |
| Lead-to-conversion rate | Conversions ? leads ? 100 |

Ratios use the summed inputs for each date, channel, and portfolio. A zero denominator yields `null` in the API and **Unavailable** with a reason in the dashboard. The fixture is synthetic, covers two days, and illustrates how to investigate a decision. It provides no estimate of incremental impact. The funnel uses a heuristic estimate of qualified leads.

## Reporting dates and imports

Enter a **Reporting date** when adding a campaign, or supply `reporting_date` in a CSV or JSON import. Use a valid `YYYY-MM-DD` calendar date. `created_at` records when the row was saved. CSV files need `name,channel,spend,impressions,clicks,leads,conversions,revenue`. JSON accepts a list of records or an object with a `campaigns` list. Invalid imports report the row and field and roll back the batch.

Startup adds a nullable SQLite column to existing campaign tables. Legacy rows and older imports without a reporting date stay undated. They contribute to totals without a date filter and are excluded from date-filtered views and trend points. Bounds are inclusive. Repeated name and channel pairs can represent different reporting dates. Duplicate pairs on the same date, including two undated rows, are rejected.

The dashboard and optional Gemini campaign and market tools apply the same portfolio, reporting dates, channel, and performance filters. Campaigns, saved scores, and documents are scoped to the signed-in user.

## Explainable lead prioritization

`lead-score-v1` is a versioned rules-based method. It adds up to 30 points for engagement, 25 for budget fit, 20 for company size fit, 20 for intent, and 5 for recency. Scores of 75 or more are **Hot**, 45 through 74.99 are **Warm**, and lower scores are **Cold**. The score is a heuristic priority, with no calibrated conversion probability or observed percentile distribution.

The default next step comes from rules. Requesting a Gemini next step can change the recommendation text and its source label. The underlying score and contributions are calculated locally.

## Optional document search and Gemini tools

Document uploads (TXT, PDF, DOCX) store extracted chunks in SQLite. Keyless search uses a versioned 128-dimensional local token-hash index in Chroma. Gemini can generate an answer from retrieved excerpts when configured. Campaign, sales, and market generators also require Gemini.

Set `RAG_EMBEDDING_BACKEND=gemini` to use the pinned Gemini embedding profile for a new library. Each library keeps its backend, model, and vector dimension. An unavailable Gemini embedding service returns a clear status. Use **Rebuild index locally** to rebuild the signed-in user?s library from SQLite, including older libraries whose embedding configuration was never recorded. Rebuilding preserves document records and previous collections. Local token hashing offers basic lexical similarity.

## Verification and releases

```sh
python -m pip install -r requirements-dev.txt
python -m pytest -q
ruff check --select F,E9 backend tests scripts evals
python evals/run_evals.py
npm --prefix frontend ci
npm --prefix frontend run build
python scripts/create_release.py --output neuromarket-release.zip
```

The evaluation command runs six **fixture-based rubric smoke tests** against hard-coded responses. Scores in the generated JSON and CSV describe the rubric fixtures. The backend suite separately tests local retrieval, account isolation, and controlled Gemini responses. Live Gemini verification requires a key. [Evaluation methodology](evals/README.md)

The release ZIP contains source, the synthetic fixture, and the README screenshot. See [LICENSE](LICENSE) for licensing.
