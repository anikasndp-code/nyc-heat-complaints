"""
api.py - a small REST API that serves the results of the NYC heat project.

It reads the summary tables that etl.py and model.py saved in data/nyc_heat.db.

Run it with:   uvicorn api:app --reload
Then open:     http://127.0.0.1:8000/docs   (FastAPI makes this test page automatically)
"""

import sqlite3
from fastapi import FastAPI, HTTPException

SUMMARY_DB = "data/nyc_heat.db"

app = FastAPI(title="NYC Heat Complaints API")


def run_query(sql, params=()):
    """Run a SQL query on the summary database and return the rows as a list of dicts."""
    db = sqlite3.connect(SUMMARY_DB)
    db.row_factory = sqlite3.Row            # lets us turn each row into a dict
    rows = db.execute(sql, params).fetchall()
    db.close()
    return [dict(row) for row in rows]


# GET /  ->  a simple check that the API is running
@app.get("/")
def home():
    return {"message": "NYC Heat Complaints API is running. Go to /docs to try it."}


# GET /zips/slowest?limit=10  ->  the zips with the longest median resolution times
@app.get("/zips/slowest")
def slowest_zips(limit: int = 10):
    return run_query(
        "SELECT * FROM zip_metrics ORDER BY median_hours DESC LIMIT ?",
        (limit,),
    )


# GET /zips/10001  ->  metrics for one zip code
@app.get("/zips/{zip_code}")
def get_zip(zip_code: str):
    rows = run_query("SELECT * FROM zip_metrics WHERE zip = ?", (zip_code,))
    if not rows:
        # 404 = "not found": this zip isn't in our data
        raise HTTPException(status_code=404, detail="Zip code not found")
    return rows[0]


# GET /forecast  ->  predicted number of complaints for next month
@app.get("/forecast")
def get_forecast():
    return run_query("SELECT * FROM forecast")[0]
