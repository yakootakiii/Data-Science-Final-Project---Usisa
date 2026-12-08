# Usisa SMS Insights API

## What changed

This project now includes a read-only FastAPI service that provides aggregated SMS research findings. The service also hosts the report UI at its root URL. The report's charts and year/category explorer fetch their data from the API instead of relying on the former hard-coded monthly aggregate JavaScript file.

The API is integrated with this project's standalone report; it does not modify or connect to the separate Usisa Flutter application.

## Data flow

1. The API reads `data/engineered_features.csv` when `api.py` is imported.
2. It groups records by month and source category.
3. For each group it calculates the record count, text-eligible count, and counts for the nine existing text indicators.
4. It serves only those aggregates. Message content, sender values, sender hashes, and record-level rows are not included in API responses.
5. The report fetches `/api/v1/aggregates` and uses those values to draw the charts and update its filters.

If the engineered dataset is regenerated, restart the API so it reloads the data.

## Run locally

From the repository root:

```powershell
python -m pip install -r requirements.txt
python -m uvicorn api:app --reload
```

- Report and explorer: `http://127.0.0.1:8000`
- Interactive API documentation: `http://127.0.0.1:8000/docs`

The report should be opened through the API server rather than directly as a file, because its dynamic data is loaded over HTTP.

## Endpoints

All endpoints are read-only `GET` requests under `/api/v1`.

| Endpoint | Purpose |
|---|---|
| `/metadata` | Dataset source, date coverage, indicator definitions, and limitations. |
| `/summary` | Collection-level record counts, spam share, text eligibility, and coverage. |
| `/aggregates` | Monthly/category records used by the report. Optional `year` and `category` filters are supported. |
| `/categories` | Record and eligible-text counts by category. Optional `year` filter. |
| `/trends` | Monthly record counts, spam counts, and spam shares. Optional `year` filter. |
| `/indicators` | Indicator counts and eligible-text rates, optionally filtered by `year` and `category`. |

Example requests:

```text
GET /api/v1/summary
GET /api/v1/aggregates?year=2024&category=spam
GET /api/v1/trends?year=2024
GET /api/v1/indicators?year=2024&category=spam
```

The aggregates response contains `items` with `month`, `cat`, `n`, `eligible`, and `hits`. The `hits` array follows the order in `indicator_definitions`. Rates are fractions between 0 and 1; when no text is eligible, the indicator rate is `null`, not zero. Invalid years or categories return HTTP 422.

## Data interpretation and boundaries

- The dataset is a limited historical collection, not a representative sample of the Philippines.
- Spam is the dataset's source label, not confirmation of fraud.
- Text indicators are heuristic and have not been manually validated.
- Text analysis excludes records flagged as redacted; the API does not infer a missing indicator as a negative.
- This is a local research/demo API, not a live threat feed or a production-ready public service. Authentication, deployment hardening, and integration into the separate Flutter application are outside this change.

## Verification

- `python -m unittest discover -s tests -v`: six API tests pass, covering the response counts, filtering, validation, redaction-aware rates, aggregate-only responses, and report hosting.
- `node --check report\script.js` and `node --check report\config.js`: JavaScript syntax checks pass.
- Browser smoke test: the report connected to the API, rendered the charts, and filtering to 2024 spam showed 449 records.
