"""
test_api.py - automated tests for the API and the data behind it.

Run them with:   pytest
GitHub Actions also runs these automatically on every push.
"""

from fastapi.testclient import TestClient
from api import app, run_query

client = TestClient(app)   # a fake browser that sends requests to our API


# ------------------------- API tests -------------------------

def test_home_works():
    response = client.get("/")
    assert response.status_code == 200


def test_slowest_zips_are_sorted():
    response = client.get("/zips/slowest?limit=5")
    zips = response.json()
    assert response.status_code == 200
    assert len(zips) == 5
    hours = [z["median_hours"] for z in zips]
    assert hours == sorted(hours, reverse=True)   # slowest first


def test_known_zip_returns_data():
    first_zip = client.get("/zips/slowest?limit=1").json()[0]["zip"]
    response = client.get(f"/zips/{first_zip}")
    assert response.status_code == 200
    assert response.json()["zip"] == first_zip


def test_unknown_zip_returns_404():
    response = client.get("/zips/99999")
    assert response.status_code == 404


def test_forecast_is_positive():
    response = client.get("/forecast")
    assert response.status_code == 200
    assert response.json()["predicted_complaints"] > 0


# ---------------------- Data quality tests ----------------------

def test_every_zip_has_enough_complaints():
    rows = run_query("SELECT * FROM zip_metrics WHERE complaint_count < 100")
    assert rows == []


def test_no_missing_or_negative_values():
    rows = run_query(
        "SELECT * FROM zip_metrics "
        "WHERE median_hours IS NULL OR median_hours < 0 OR median_income IS NULL"
    )
    assert rows == []
