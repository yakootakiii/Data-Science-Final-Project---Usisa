# Usisa research report

Run the API and report from the repository root:

```powershell
python -m pip install -r requirements.txt
python -m uvicorn api:app --reload
```

Open `http://127.0.0.1:8000` to view the report, or `http://127.0.0.1:8000/docs` for the interactive API documentation. The report loads its aggregate data from `/api/v1/aggregates`; if the API is unavailable, the explorer displays a startup/error message instead of silently using stale data.

The API derives aggregates from `data/engineered_features.csv`. It exposes monthly/category counts and text-eligibility-aware indicator totals, not SMS text, sender identifiers, or message-level records. See the repository README for all endpoints and their intended use. The API is a local research/demo service, not a live threat feed.

`index.html` contains the report content, `style.css` the design, `script.js` the API-backed interactions, and `config.js` the dataset-selection labels and researcher-defined ratings. The figures are exported from the completed EDA. The report can be printed using the header button.
