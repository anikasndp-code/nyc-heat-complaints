"""
model.py - two simple models built on the summary tables from etl.py.

Part 1 (regression):  predict a zip's median resolution time from its income
                      and complaint count
Part 2 (forecast):    predict next month's complaint count using lag features
                      (last month's count and the count 12 months ago)

Run it after etl.py with:  python model.py
"""

import sqlite3
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import r2_score, mean_absolute_error

SUMMARY_DB = "data/nyc_heat.db"


# ---------------------------------------------------------------
# Load the summary tables that etl.py built
# ---------------------------------------------------------------
db = sqlite3.connect(SUMMARY_DB)
zip_metrics = pd.read_sql("SELECT * FROM zip_metrics", db)
monthly = pd.read_sql("SELECT * FROM monthly_counts", db)


# ---------------------------------------------------------------
# PART 1: Regression - what explains slow resolution times by zip?
# ---------------------------------------------------------------
X = zip_metrics[["median_income", "complaint_count"]]   # inputs (features)
y = zip_metrics["median_hours"]                         # what we predict (target)

# Hold out 20% of zips to test the model on data it never saw
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

regression = LinearRegression()
regression.fit(X_train, y_train)
predictions = regression.predict(X_test)

print("REGRESSION (zip resolution time)")
print("  R-squared:", round(r2_score(y_test, predictions), 2))
print("  MAE (hours):", round(mean_absolute_error(y_test, predictions), 1))


# ---------------------------------------------------------------
# PART 2: Forecast - how many complaints next month?
# ---------------------------------------------------------------
# The data export ended partway through the last month, so that month is incomplete.
# Drop it so it doesn't look like a sudden drop in complaints.
monthly = monthly.iloc[:-1].copy()

# Lag features: the model looks at past values to predict the current month
monthly["last_month"] = monthly["complaints"].shift(1)        # 1 month ago
monthly["same_month_last_year"] = monthly["complaints"].shift(12)  # 12 months ago (seasonality)
history = monthly.dropna()   # early months have no 12-month history yet

features = ["last_month", "same_month_last_year"]

# Time series rule: train on the past, test on the most recent months (no shuffling!)
train = history.iloc[:-6]
test = history.iloc[-6:]

forecaster = LinearRegression()
forecaster.fit(train[features], train["complaints"])
test_predictions = forecaster.predict(test[features])

print("FORECAST (monthly complaints)")
print("  Tested on the last 6 months:", list(test["month"]))
print("  MAE (complaints per month):", round(mean_absolute_error(test["complaints"], test_predictions)))

# Predict the next month, using the most recent real values as its lags
next_month = pd.Period(monthly["month"].iloc[-1], freq="M") + 1
next_inputs = pd.DataFrame({
    "last_month": [monthly["complaints"].iloc[-1]],
    "same_month_last_year": [monthly["complaints"].iloc[-12]],
})
next_prediction = forecaster.predict(next_inputs)[0]
print("  Forecast for", next_month, ":", round(next_prediction), "complaints")

# Save the forecast so the API can serve it
forecast = pd.DataFrame({"month": [str(next_month)], "predicted_complaints": [round(next_prediction)]})
forecast.to_sql("forecast", db, if_exists="replace", index=False)
db.close()
print("Saved forecast to", SUMMARY_DB)
