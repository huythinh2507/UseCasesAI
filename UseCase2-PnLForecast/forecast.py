"""
P&L Rolling Forecast — Use Case #2.

Reads the consolidated warehouse from Use Case #4 (../UseCase4-DataFoundation),
trains a Prophet model on historical REVENUE to forecast 6 future months
that don't exist in the data yet, derives COGS/Opex from recent run-rates,
then applies best/base/worst scenarios on top of the forecast.

This is the part the open-source repos don't provide out of the box
(per Open-Source-Repos-by-UseCase.md's own gap note) — scenario simulation
on top of a real forecast, not just a % replay of historical months.
"""

import numpy as np
import pandas as pd
from prophet import Prophet
from sklearn.metrics import mean_absolute_error
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import warnings
warnings.filterwarnings("ignore")

WAREHOUSE_PATH = "../UseCase4-DataFoundation/output/warehouse_monthly.csv"
FORECAST_MONTHS = 6
TRAIN_RATIO_LOOKBACK = 6     # months used to estimate recent cogs%/opex run-rate
SCENARIO_PCT = {"best": 0.10, "base": 0.0, "worst": -0.15}

# ── Load consolidated P&L from Use Case #4 ─────────────────────────────────────
warehouse = pd.read_csv(WAREHOUSE_PATH)
warehouse["period"] = pd.to_datetime(warehouse["period"])
warehouse = warehouse.sort_values("period").reset_index(drop=True)

n = len(warehouse)
train_n = n - FORECAST_MONTHS  # holdout the last 6 known months to measure accuracy

# ── Train Prophet on revenue ────────────────────────────────────────────────
prophet_df = warehouse[["period", "revenue"]].rename(columns={"period": "ds", "revenue": "y"})
train = prophet_df.iloc[:train_n]
test = prophet_df.iloc[train_n:]

model = Prophet(yearly_seasonality=False, weekly_seasonality=False, daily_seasonality=False,
                 interval_width=0.80, changepoint_prior_scale=0.05)
model.fit(train)

future = model.make_future_dataframe(periods=len(test) + FORECAST_MONTHS, freq="MS")
fc = model.predict(future)

holdout = fc[fc["ds"].isin(test["ds"])]
mae = mean_absolute_error(test["y"].values, holdout["yhat"].values)
mape = (abs(test["y"].values - holdout["yhat"].values) / test["y"].values).mean() * 100

print(f"Trained on {train_n} months, holdout test {len(test)} months")
print(f"Revenue forecast accuracy -> MAE: {mae:,.0f} | MAPE: {mape:.1f}%")

# ── Future-only revenue forecast (months that don't exist in the data yet) ────
future_only = fc[~fc["ds"].isin(prophet_df["ds"])][["ds", "yhat", "yhat_lower", "yhat_upper"]].copy()
future_only.columns = ["period", "revenue_base", "revenue_lower", "revenue_upper"]

# ── Derive recent COGS% and Opex run-rate to convert revenue -> net income ────
recent = warehouse.tail(TRAIN_RATIO_LOOKBACK)
cogs_pct = (recent["cogs"] / recent["revenue"]).mean()
opex_runrate = recent["opex"].mean()

print(f"\nRecent COGS%% of revenue: {cogs_pct:.1%} | Recent avg monthly opex: {opex_runrate:,.0f}")

def to_pnl(revenue_series):
    cogs = revenue_series * cogs_pct
    gross_profit = revenue_series - cogs
    net_income = gross_profit - opex_runrate
    return cogs, gross_profit, net_income

future_only["cogs"], future_only["gross_profit"], future_only["net_income"] = to_pnl(future_only["revenue_base"])

# ── Scenario simulation on top of the FORECAST (not historical replay) ────────
scenarios = {}
for name, pct in SCENARIO_PCT.items():
    rev = future_only["revenue_base"] * (1 + pct)
    cogs, gross_profit, net_income = to_pnl(rev)
    scenarios[name] = pd.DataFrame({
        "period": future_only["period"],
        "revenue": rev, "cogs": cogs, "gross_profit": gross_profit, "net_income": net_income,
    })

print("\n--- 6-Month Forward P&L Forecast (base case) ---")
print(future_only[["period", "revenue_base", "net_income"]].to_string(index=False, float_format="{:,.0f}".format))

# ── Profit warning ──────────────────────────────────────────────────────────
loss_months = scenarios["base"][scenarios["base"]["net_income"] < 0]
print("\n--- Profit Warning ---")
if not loss_months.empty:
    first = loss_months.iloc[0]
    print(f"[ALERT] Base-case forecast shows a loss starting {first['period'].date()} (net income {first['net_income']:,.0f})")
else:
    print("[OK] No loss-making month projected in the base case over the next 6 months.")

# ── Save outputs ─────────────────────────────────────────────────────────────
out = scenarios["base"].merge(
    scenarios["worst"][["period", "net_income"]].rename(columns={"net_income": "net_income_worst"}),
    on="period",
).merge(
    scenarios["best"][["period", "net_income"]].rename(columns={"net_income": "net_income_best"}),
    on="period",
)
out.to_csv("output/pnl_forecast_6m.csv", index=False)

# ── Chart: historical + forecast scenarios ─────────────────────────────────────
fig, ax = plt.subplots(figsize=(14, 6))
ax.plot(warehouse["period"], warehouse["net_income"], "o-", color="#2563eb", label="Actual net income", linewidth=2)
for name, df in scenarios.items():
    style = {"best": ("--", "#16a34a"), "base": ("-", "#f59e0b"), "worst": ("--", "#dc2626")}[name]
    ax.plot(df["period"], df["net_income"], style[0], color=style[1], marker="s", label=f"Forecast ({name})", linewidth=2)
ax.axhline(0, color="gray", linestyle=":", linewidth=1)
ax.axvline(warehouse["period"].iloc[-1], color="gray", linestyle="--", linewidth=1, alpha=0.6)
ax.set_title("P&L Net Income — Actuals vs 6-Month Forecast (Best/Base/Worst)", fontsize=14, fontweight="bold")
ax.set_xlabel("Period")
ax.set_ylabel("Net Income")
ax.legend()
ax.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig("output/forecast_chart.png", dpi=150)
print("\nChart saved  -> output/forecast_chart.png")
print("Forecast CSV -> output/pnl_forecast_6m.csv")
