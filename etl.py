"""
etl.py - a simple ETL pipeline for NYC 311 heat/hot water complaints.

E (Extract):   read the raw complaints CSV and the Census income CSV
T (Transform): clean the data in pandas
L (Load):      save it to a SQLite database, then use SQL to build summary tables

Run it with:  python3 etl.py
"""

import sqlite3
import pandas as pd


# ---------------------------------------------------------------
# File locations
# ---------------------------------------------------------------
COMPLAINTS_CSV = "data/raw/311_heat_complaints.csv"
INCOME_CSV = "data/raw/acs_median_income.csv"

FULL_DB = "data/nyc_heat_full.db"   # all clean complaints (big, stays on my laptop)
SUMMARY_DB = "data/nyc_heat.db"     # small summary tables (goes on GitHub, used by the API)


# ---------------------------------------------------------------
# EXTRACT + TRANSFORM: complaints
# ---------------------------------------------------------------
def clean_complaints():
    # Read only the columns we need
    df = pd.read_csv(
        COMPLAINTS_CSV,
        usecols=["Unique Key", "Created Date", "Closed Date", "Incident Zip"],
        low_memory=False,
    )
    print("Raw complaints:", len(df))

    # Turn the date text into real dates
    date_format = "%m/%d/%Y %I:%M:%S %p"
    df["created_date"] = pd.to_datetime(df["Created Date"], format=date_format)
    df["closed_date"] = pd.to_datetime(df["Closed Date"], format=date_format)

    # How long each complaint took to resolve, in hours
    df["resolution_hours"] = (df["closed_date"] - df["created_date"]).dt.total_seconds() / 3600

    # Data quality rules:
    df = df.dropna(subset=["resolution_hours"])          # 1. drop complaints that were never closed
    df = df[df["resolution_hours"] >= 0]                 # 2. drop negative times (data entry errors)
    df = df.dropna(subset=["Incident Zip"])              # 3. drop complaints with no zip code
    df = df.drop_duplicates(subset=["Unique Key"]).copy()  # 4. keep one row per complaint

    # Zip codes come in as numbers like 10001.0 -> make them text like "10001"
    df["zip"] = df["Incident Zip"].astype(int).astype(str)

    # Keep clean, simple column names
    df = df.rename(columns={"Unique Key": "complaint_id"})
    df = df[["complaint_id", "created_date", "zip", "resolution_hours"]]

    print("Clean complaints:", len(df))
    return df


# ---------------------------------------------------------------
# EXTRACT + TRANSFORM: income
# ---------------------------------------------------------------
def clean_income():
    # skiprows=[1] skips the second header row the Census file has
    income = pd.read_csv(INCOME_CSV, skiprows=[1], dtype=str)

    # Keep the zip name and median income, with friendly names
    income = income[["NAME", "B19013_001E"]].copy()
    income.columns = ["zip_raw", "median_income"]

    # "250,000+" -> 250000 ; "-" means no estimate -> becomes missing (NaN)
    income["median_income"] = (
        income["median_income"]
        .str.replace(",", "")
        .str.replace("+", "")
        .str.replace("-", "")
    )
    income["median_income"] = pd.to_numeric(income["median_income"], errors="coerce")

    # "ZCTA5 10004" -> "10004"
    income["zip"] = income["zip_raw"].str[-5:]

    # Drop zips with no income estimate
    income = income.dropna(subset=["median_income"])

    print("Zips with income:", len(income))
    return income[["zip", "median_income"]]


# ---------------------------------------------------------------
# LOAD: SQL that builds the summary ("gold") tables
# ---------------------------------------------------------------
SUMMARY_SQL = """
-- Table 1: median resolution time per zip, joined with income

DROP TABLE IF EXISTS zip_metrics;

CREATE TABLE zip_metrics AS
WITH ranked AS (
    -- Step 1: inside each zip, number the complaints from fastest to slowest,
    --         and count how many complaints the zip has
    SELECT
        zip,
        resolution_hours,
        ROW_NUMBER() OVER (PARTITION BY zip ORDER BY resolution_hours) AS row_num,
        COUNT(*)     OVER (PARTITION BY zip)                           AS total
    FROM complaints
),
medians AS (
    -- Step 2: the median is the middle row
    --         (if there are two middle rows, AVG takes their average)
    SELECT
        zip,
        total AS complaint_count,
        AVG(resolution_hours) AS median_hours
    FROM ranked
    WHERE row_num IN ((total + 1) / 2, (total + 2) / 2)
    GROUP BY zip, total
)
-- Step 3: attach each zip's income, and keep only zips with enough complaints
SELECT
    medians.zip,
    medians.complaint_count,
    ROUND(medians.median_hours, 2) AS median_hours,
    income.median_income
FROM medians
JOIN income ON income.zip = medians.zip
WHERE medians.complaint_count >= 100;


-- Table 2: number of complaints per month (used for the forecast)

DROP TABLE IF EXISTS monthly_counts;

CREATE TABLE monthly_counts AS
SELECT
    strftime('%Y-%m', created_date) AS month,   -- 2024-01-15 08:02 -> 2024-01
    COUNT(*) AS complaints
FROM complaints
GROUP BY month
ORDER BY month;
"""


def load(complaints, income):
    # 1. Save the clean data into the full database
    #    if_exists="replace" means rerunning never creates duplicates
    full = sqlite3.connect(FULL_DB)
    complaints.to_sql("complaints", full, if_exists="replace", index=False)
    income.to_sql("income", full, if_exists="replace", index=False)

    # 2. Run the SQL to build the summary tables
    full.executescript(SUMMARY_SQL)
    zip_metrics = pd.read_sql("SELECT * FROM zip_metrics", full)
    monthly_counts = pd.read_sql("SELECT * FROM monthly_counts", full)
    full.close()

    # 3. Save just the small summary tables into the database the API will use
    summary = sqlite3.connect(SUMMARY_DB)
    zip_metrics.to_sql("zip_metrics", summary, if_exists="replace", index=False)
    monthly_counts.to_sql("monthly_counts", summary, if_exists="replace", index=False)
    summary.close()

    # 4. Print results to check against the resume
    r = zip_metrics["median_income"].corr(zip_metrics["median_hours"])
    print("Zips in zip_metrics:", len(zip_metrics))
    print("Correlation between income and resolution time:", round(r, 2))
    print("Months in monthly_counts:", len(monthly_counts))


# ---------------------------------------------------------------
# Run the pipeline: Extract + Transform, then Load
# ---------------------------------------------------------------
if __name__ == "__main__":
    complaints = clean_complaints()
    income = clean_income()
    load(complaints, income)
    print("Done!")
