# NYC Heat Complaint Analysis

![Tests](https://github.com/anikasndp-code/nyc-heat-complaints/actions/workflows/tests.yml/badge.svg)

Do NYC neighborhoods differ in how long heat/hot water complaints take to resolve, and how does that relate to income?

This project turns 880,000+ NYC 311 complaints into a small data pipeline: clean the raw data, load it into SQLite, build summary tables with SQL, model the results, and serve them through a live API.

**Live API:** https://nyc-heat-complaints-api.onrender.com/docs
(Free hosting: the first request after a quiet period can take ~50 seconds to wake up.)

## Pipeline

```
Raw CSVs (311 complaints + Census income)
      │
      ▼
etl.py      Extract → Transform (clean in pandas) → Load (SQLite) → SQL summary tables
      │
      ▼
model.py    Regression (zip resolution time) + monthly forecast with lag features
      │
      ▼
api.py      FastAPI REST API serving the results
      │
      ▼
test_api.py + GitHub Actions   Tests run automatically on every push
```

## Data

- **NYC 311 Service Requests**: heat/hot water complaints, Oct 2023 – Jun 2026 (NYC Open Data)
- **Census ACS 5-year estimates**: median household income by zip code (table B19013)

The raw files are not stored in this repo (too large). `data/nyc_heat.db` holds the small summary tables the API uses.

## Data quality rules (etl.py)

1. Drop complaints that were never closed (no resolution time)
2. Drop negative resolution times (data entry errors)
3. Drop complaints with no zip code
4. Keep one row per complaint ID (no duplicates)
5. Only report zips with at least 100 complaints, so each median is reliable

886,049 raw complaints → 869,863 clean complaints.

## Results

| Finding | Result |
|---|---|
| Zips analyzed (100+ complaints, with income data) | 169 |
| Correlation: income vs. median resolution time | r = 0.35 (weak; higher-income zips were slightly slower) |
| Regression (income + complaint count → median hours) | R² = 0.47, MAE ≈ 2.6 hours on a held-out 20% of zips |
| Monthly forecast (lag-1 and lag-12 features) | MAE ≈ 5,100 complaints/month on the last 6 months |

Complaints are strongly seasonal, peaking every winter. With only two full winters of history, the forecast is rough; the 12-month lag captures the seasonal pattern.

![Complaints over time](complaints_over_time.png)
![Resolution time vs. income](resolution_vs_income.png)

## API endpoints

| Endpoint | Returns |
|---|---|
| `GET /zips/slowest?limit=10` | Zips with the longest median resolution times |
| `GET /zips/{zip_code}` | Metrics for one zip (404 if not found) |
| `GET /forecast` | Predicted complaints for the next month |

## Run it yourself

```
pip install -r requirements.txt
python etl.py          # needs the raw CSVs in data/raw/
python model.py
uvicorn api:app --reload    # then open http://127.0.0.1:8000/docs
pytest
```

## Tools

Python, pandas, SQL (SQLite, window functions), scikit-learn, FastAPI, pytest, GitHub Actions, Render
