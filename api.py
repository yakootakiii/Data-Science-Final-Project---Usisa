"""Read-only API for the project's aggregated SMS research data."""

from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles


ROOT = Path(__file__).resolve().parent
REPORT_DIR = ROOT / "report"
FEATURES_PATH = ROOT / "data" / "engineered_features.csv"
INDICATORS = (
    ("reward", "Reward language"),
    ("explicit_url", "Explicit URL markers"),
    ("account_security", "Account security"),
    ("domain_like", "Domain-like patterns"),
    ("money_reference", "Money references"),
    ("click_prompt", "Click prompts"),
    ("urgency", "Urgency"),
    ("contact_prompt", "Contact prompts"),
    ("job_offer", "Job offers"),
)
CATEGORIES = ("spam", "ads", "gov", "notifs", "otp")


def load_aggregates(path: Path = FEATURES_PATH) -> list[dict[str, object]]:
    """Aggregate the engineered data without returning message-level fields."""
    if not path.is_file():
        raise FileNotFoundError(
            f"Engineered dataset not found at {path}. "
            "Run the project's cleaning and feature-engineering steps first."
        )

    grouped: dict[tuple[str, str], dict[str, object]] = defaultdict(
        lambda: {"month": "", "cat": "", "n": 0, "eligible": 0, "hits": [0] * len(INDICATORS)}
    )
    with path.open(encoding="utf-8-sig", newline="") as dataset:
        for row in csv.DictReader(dataset):
            month = row["month"]
            category = row["category"]
            if category not in CATEGORIES:
                raise ValueError(f"Unexpected category in engineered dataset: {category}")

            aggregate = grouped[(month, category)]
            aggregate["month"] = month
            aggregate["cat"] = category
            aggregate["n"] = int(aggregate["n"]) + 1

            if row["text_eligible"].strip().lower() == "true":
                aggregate["eligible"] = int(aggregate["eligible"]) + 1
                hits = aggregate["hits"]
                assert isinstance(hits, list)
                for index, (key, _) in enumerate(INDICATORS):
                    if row[f"has_{key}"].strip().lower() == "true":
                        hits[index] += 1

    if not grouped:
        raise ValueError(f"Engineered dataset contains no records: {path}")

    return sorted(grouped.values(), key=lambda item: (str(item["month"]), str(item["cat"])))


AGGREGATES = load_aggregates()
YEARS = sorted({int(str(item["month"])[:4]) for item in AGGREGATES})
DATE_RANGE = (min(str(item["month"]) for item in AGGREGATES), max(str(item["month"]) for item in AGGREGATES))

app = FastAPI(
    title="Usisa SMS Insights API",
    description=(
        "Read-only historical, aggregate SMS insights for the Usisa research project. "
        "Results describe this collection and are not fraud predictions."
    ),
    version="1.0.0",
)


def filtered_aggregates(
    year: int | None = None,
    category: str | None = None,
) -> list[dict[str, object]]:
    return [
        item
        for item in AGGREGATES
        if (year is None or str(item["month"]).startswith(f"{year:04d}"))
        and (category is None or item["cat"] == category)
    ]


def validate_year(year: int | None) -> None:
    if year is not None and year not in YEARS:
        raise HTTPException(
            status_code=422,
            detail=f"year must be one of: {', '.join(map(str, YEARS))}",
        )


def category_summary(items: list[dict[str, object]]) -> list[dict[str, object]]:
    totals: dict[str, dict[str, int]] = {
        category: {"records": 0, "eligible": 0} for category in CATEGORIES
    }
    for item in items:
        category = str(item["cat"])
        totals[category]["records"] += int(item["n"])
        totals[category]["eligible"] += int(item["eligible"])

    total_records = sum(values["records"] for values in totals.values())
    return [
        {
            "category": category,
            **values,
            "record_share": values["records"] / total_records if total_records else None,
        }
        for category, values in totals.items()
    ]


@app.get("/api/v1/metadata")
def metadata() -> dict[str, object]:
    records = sum(int(item["n"]) for item in AGGREGATES)
    return {
        "dataset": "PH Spam + Marketing SMS",
        "source": "https://www.kaggle.com/datasets/scottleechua/ph-spam-marketing-sms-w-timestamps",
        "date_range": {"start_month": DATE_RANGE[0], "end_month": DATE_RANGE[1]},
        "record_count": records,
        "categories": list(CATEGORIES),
        "indicator_definitions": [
            {"key": key, "label": label} for key, label in INDICATORS
        ],
        "data_scope": "Historical aggregates only; no message text or sender identifiers are served.",
        "limitations": [
            "This collection is not representative of the Philippine population.",
            "Spam is a source label, not confirmed fraud.",
            "Text indicators are heuristic and have not been manually validated.",
            "Text comparisons exclude records marked as redacted.",
        ],
    }


@app.get("/api/v1/summary")
def summary() -> dict[str, object]:
    records = sum(int(item["n"]) for item in AGGREGATES)
    spam = sum(int(item["n"]) for item in AGGREGATES if item["cat"] == "spam")
    eligible = sum(int(item["eligible"]) for item in AGGREGATES)
    return {
        "records": records,
        "spam_records": spam,
        "spam_share": spam / records if records else None,
        "text_eligible_records": eligible,
        "redaction_flagged_records": records - eligible,
        "date_range": {"start_month": DATE_RANGE[0], "end_month": DATE_RANGE[1]},
    }


@app.get("/api/v1/aggregates")
def aggregates(
    year: int | None = Query(default=None, description="Filter by collection year"),
    category: str | None = Query(default=None, description="Filter by source category"),
) -> dict[str, object]:
    validate_year(year)
    if category is not None and category not in CATEGORIES:
        raise HTTPException(
            status_code=422,
            detail=f"category must be one of: {', '.join(CATEGORIES)}",
        )
    return {
        "items": filtered_aggregates(year=year, category=category),
        "indicator_definitions": [
            {"key": key, "label": label} for key, label in INDICATORS
        ],
    }


@app.get("/api/v1/categories")
def categories(
    year: int | None = Query(default=None, description="Filter by collection year"),
) -> dict[str, object]:
    validate_year(year)
    return {"year": year, "categories": category_summary(filtered_aggregates(year=year))}


@app.get("/api/v1/trends")
def trends(
    year: int | None = Query(default=None, description="Filter by collection year"),
) -> dict[str, object]:
    validate_year(year)
    by_month: dict[str, dict[str, int]] = defaultdict(
        lambda: {"records": 0, "spam": 0}
    )
    for item in filtered_aggregates(year=year):
        month = str(item["month"])
        by_month[month]["records"] += int(item["n"])
        if item["cat"] == "spam":
            by_month[month]["spam"] += int(item["n"])

    return {
        "year": year,
        "months": [
            {
                "month": month,
                **values,
                "spam_share": values["spam"] / values["records"] if values["records"] else None,
            }
            for month, values in sorted(by_month.items())
        ],
    }


@app.get("/api/v1/indicators")
def indicators(
    year: int | None = Query(default=None, description="Filter by collection year"),
    category: str | None = Query(default=None, description="Filter by source category"),
) -> dict[str, object]:
    validate_year(year)
    if category is not None and category not in CATEGORIES:
        raise HTTPException(
            status_code=422,
            detail=f"category must be one of: {', '.join(CATEGORIES)}",
        )

    items = filtered_aggregates(year=year, category=category)
    by_category: dict[str, dict[str, object]] = {}
    for item in items:
        name = str(item["cat"])
        aggregate = by_category.setdefault(
            name, {"eligible": 0, "counts": [0] * len(INDICATORS)}
        )
        aggregate["eligible"] = int(aggregate["eligible"]) + int(item["eligible"])
        counts = aggregate["counts"]
        hits = item["hits"]
        assert isinstance(counts, list) and isinstance(hits, list)
        for index, count in enumerate(hits):
            counts[index] += int(count)

    return {
        "year": year,
        "categories": [
            {
                "category": name,
                "eligible": int(aggregate["eligible"]),
                "indicators": [
                    {
                        "key": key,
                        "label": label,
                        "count": int(aggregate["counts"][index]),
                        "rate": (
                            int(aggregate["counts"][index]) / int(aggregate["eligible"])
                            if int(aggregate["eligible"])
                            else None
                        ),
                    }
                    for index, (key, label) in enumerate(INDICATORS)
                ],
            }
            for name, aggregate in by_category.items()
        ],
    }


app.mount("/", StaticFiles(directory=REPORT_DIR, html=True), name="report")
