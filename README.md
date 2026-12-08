# Usisa Data Science Project

Research question: How do temporal patterns and message characteristics differ between spam and other SMS categories in a Philippine SMS collection, and how can these findings help Usisa users recognize potentially suspicious messages?

Application: https://github.com/heliokii/Usisa

Primary dataset: https://www.kaggle.com/datasets/scottleechua/ph-spam-marketing-sms-w-timestamps

## Start here
Install the requirements and run the local API/report server:

```powershell
python -m pip install -r requirements.txt
python -m uvicorn api:app --reload
```

Open `http://127.0.0.1:8000` for the report and interactive explorer, or `http://127.0.0.1:8000/docs` to explore the API. The final defense presentation is in `presentation/usisa_final_defense.pptx`.

The API reads `data/engineered_features.csv` and serves only monthly/category aggregates. It never returns SMS text, sender identifiers, or message-level records. This integrates the API with the research report; it does not modify the separate Usisa Flutter application.

### API endpoints
- `GET /api/v1/metadata`: dataset provenance, coverage, definitions, and limitations.
- `GET /api/v1/summary`: collection-level counts and eligible-text counts.
- `GET /api/v1/aggregates?year=2024&category=spam`: monthly/category aggregates used by the report. Both filters are optional.
- `GET /api/v1/categories?year=2024`: record and eligible-text totals by category.
- `GET /api/v1/trends?year=2024`: monthly record counts and spam shares.
- `GET /api/v1/indicators?year=2024&category=spam`: heuristic indicator counts and rates; rates are `null` when no text is eligible.

The API is a local research/demo service, not a production threat feed. Its findings describe this collection and are not fraud predictions.
See [API_IMPLEMENTATION.md](./API_IMPLEMENTATION.md) for the data flow, response shape, interpretation notes, and verification details.

## Organization
- `data/original/`: six original archives, renamed for clarity (original upload numbers 5–10 respectively: PH Spam + Marketing, Tagalog, Philippine Spam, UCI, PhiUSIIL, Malicious URLs). Mendeley was not supplied.
- `data/`: cleaned and engineered datasets and text subsets.
- `data/audit/`: cleaning summary, duplicate and quarantine logs.
- `analysis/`: reproducible preprocessing scripts, feature documentation, EDA scripts/tables/charts and weighted evaluation matrix.
- `report/`: HTML/CSS/JS report and explorer, connected to the local API.
- `api.py`: FastAPI endpoints backed by the engineered feature dataset.
- `presentation/`: final PowerPoint defense deck and presentation instructions.



