"""
Cash flow forecast using Prophet.
Trains on 20 months of history, forecasts 6 months ahead.
Outputs: forecast CSV, performance metrics, shortfall alerts.
"""

import pandas as pd
import numpy as np
from prophet import Prophet
from sklearn.metrics import mean_absolute_error, mean_squared_error
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import warnings
warnings.filterwarnings("ignore")

SHORTFALL_THRESHOLD = 200_000
FORECAST_MONTHS     = 6
TRAIN_MONTHS        = 18

# ── Load data ────────────────────────────────────────────────────────────────
df = pd.read_csv("data/cashflow_24m.csv", parse_dates=["date"])

# Forecast net_cashflow (stationary) then integrate to get balance — better accuracy
prophet_df = df[["date", "net_cashflow"]].rename(columns={"date": "ds", "net_cashflow": "y"})

train = prophet_df.iloc[:TRAIN_MONTHS]
test  = prophet_df.iloc[TRAIN_MONTHS:]
last_known_balance = df["balance"].iloc[TRAIN_MONTHS - 1]

print(f"Training on {len(train)} months | Holdout test: {len(test)} months")

# ── Train Prophet ─────────────────────────────────────────────────────────────
model = Prophet(
    yearly_seasonality=True,
    weekly_seasonality=False,
    daily_seasonality=False,
    interval_width=0.80,
    changepoint_prior_scale=0.3,
)
model.fit(train)

# ── Forecast: holdout + future months ────────────────────────────────────────
future_periods = len(test) + FORECAST_MONTHS
future = model.make_future_dataframe(periods=future_periods, freq="ME")
forecast = model.predict(future)

# Convert net_cashflow forecasts → cumulative balance
forecast = forecast.copy()
all_future = forecast[~forecast["ds"].isin(train["ds"])].copy()
all_future["yhat_balance"]       = last_known_balance + all_future["yhat"].cumsum()
all_future["yhat_lower_balance"] = last_known_balance + all_future["yhat_lower"].cumsum()
all_future["yhat_upper_balance"] = last_known_balance + all_future["yhat_upper"].cumsum()

# ── Evaluate on holdout test set ──────────────────────────────────────────────
holdout = all_future[all_future["ds"].isin(test["ds"])].copy()
actual_balance = df["balance"].iloc[TRAIN_MONTHS:].values

mae  = mean_absolute_error(actual_balance, holdout["yhat_balance"].values)
rmse = np.sqrt(mean_squared_error(actual_balance, holdout["yhat_balance"].values))
mape = (abs(actual_balance - holdout["yhat_balance"].values) / abs(actual_balance)).mean() * 100

print("\n--- Forecast Accuracy (holdout) ---")
print(f"   MAE  : {mae:>12,.0f}")
print(f"   RMSE : {rmse:>12,.0f}")
print(f"   MAPE : {mape:>11.1f}%")

# ── Shortfall detection on future forecast ────────────────────────────────────
future_only = all_future[~all_future["ds"].isin(prophet_df["ds"])][
    ["ds", "yhat_balance", "yhat_lower_balance", "yhat_upper_balance"]].copy()
future_only.columns = ["date", "forecast_balance", "lower_bound", "upper_bound"]

shortfalls = future_only[future_only["lower_bound"] < SHORTFALL_THRESHOLD]

print("\n--- 6-Month Forward Forecast ---")
print(future_only.to_string(index=False, float_format="{:,.0f}".format))

print("\n--- Shortfall Alert ---")
if not shortfalls.empty:
    first = shortfalls.iloc[0]
    print(f"[ALERT] Cash may drop below {SHORTFALL_THRESHOLD:,} as early as {first['date'].date()}")
    print(f"   Forecast balance : {first['forecast_balance']:>12,.0f}")
    print(f"   Lower bound      : {first['lower_bound']:>12,.0f}")
else:
    print(f"[OK] No shortfall projected in the next {FORECAST_MONTHS} months.")

# ── Save outputs ──────────────────────────────────────────────────────────────
future_only.to_csv("output/forecast_6m.csv", index=False)

# ── Plot ──────────────────────────────────────────────────────────────────────
fig, ax = plt.subplots(figsize=(14, 6))

# Historical
ax.plot(df["date"], df["balance"], "o-", color="#2563eb", label="Actual balance", linewidth=2)

# Forecast
ax.plot(future_only["date"], future_only["forecast_balance"],
        "s--", color="#f59e0b", label="Forecast (base)", linewidth=2)
ax.fill_between(future_only["date"],
                future_only["lower_bound"],
                future_only["upper_bound"],
                alpha=0.25, color="#f59e0b", label="80% confidence band")

# Shortfall line
ax.axhline(SHORTFALL_THRESHOLD, color="red", linestyle=":", linewidth=1.5,
           label=f"Shortfall threshold ({SHORTFALL_THRESHOLD:,})")

# Divider between history and forecast
split_date = df["date"].iloc[-1]
ax.axvline(split_date, color="gray", linestyle="--", linewidth=1, alpha=0.6)
ax.text(split_date, ax.get_ylim()[1] * 0.95, " Forecast →",
        color="gray", fontsize=9)

ax.set_title("Cash Balance — Actuals vs 6-Month Forecast", fontsize=14, fontweight="bold")
ax.set_xlabel("Date")
ax.set_ylabel("Cash Balance (VND / USD)")
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x:,.0f}"))
ax.legend()
ax.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig("output/forecast_chart.png", dpi=150)
print("\nChart saved     -> output/forecast_chart.png")
print("Forecast CSV    -> output/forecast_6m.csv")
