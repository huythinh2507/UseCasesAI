# Execution Plan — Use Case #1: Cash Visibility & Forecast

> **Goal:** Run two open-source cash forecasting repos locally, validate the output, and produce a working demo that maps to the architecture's Cash Engine.
> **Timeline estimate:** 1–2 days for a first working demo.

---

## What We're Building Toward

```
Bank statements / ERP / AP / AR
        ↓
  [This plan: local CSV/Excel as stand-in]
        ↓
  Forecast model (time-series)
        ↓
  Output: 30–90 day cash position chart + shortfall alert
```

The two repos cover this end-to-end:
- **Abrar2652** → fast proof-of-concept, real anonymized data, notebook walkthrough
- **rezacsedu** → production-grade, multi-account, probabilistic forecasts with confidence intervals

---

## Phase 0 — Prerequisites

Install once, used by both repos.

```bash
# Python 3.10+ recommended
python --version

# Core libraries
pip install jupyter pandas numpy matplotlib scipy scikit-learn openpyxl xlrd

# For rezacsedu (heavier stack)
pip install darts prophet neuralprophet autots
```

> **Windows note:** Prophet can be tricky on Windows. Use conda if pip fails:
> ```bash
> conda install -c conda-forge prophet
> ```

---

## Phase 1 — Run Abrar2652 (Proof of Concept)

**Repo:** [Abrar2652/Cash-Flow-Forecast-Challenge-Solution-2020-TopCoder](https://github.com/Abrar2652/Cash-Flow-Forecast-Challenge-Solution-2020-TopCoder)

### Step 1.1 — Clone and open

```bash
git clone https://github.com/Abrar2652/Cash-Flow-Forecast-Challenge-Solution-2020-TopCoder
cd Cash-Flow-Forecast-Challenge-Solution-2020-TopCoder
jupyter notebook
```

Open: `Cash Flow Forecast Challenge - Solution Developement.ipynb`

### Step 1.2 — Understand the data

The repo includes real anonymized datasets:

| File | Contents |
|---|---|
| `anonymized_train_data.csv` | Historical cash flow training set |
| `test_sheet.csv` | Holdout test period |
| `China.xlsx`, `Germany.xlsx`, `US.xlsx` etc. | Country-level cash flow breakdowns |
| `Target_Rates_USD-2019.xls` | FX rates for multi-currency normalization |

Run the first 3–4 cells to inspect the data shape and column names before proceeding.

### Step 1.3 — Run the notebook end-to-end

The notebook covers:
1. Data loading and exploration
2. Cash flow pattern analysis across countries
3. Feature engineering and preprocessing
4. ML model training (SciPy-based)
5. Forecast evaluation on the test set
6. Prediction output

**Expected output:** Forecast values for the test period with model performance metrics (MAE, RMSE or similar).

### Step 1.4 — Validate

Check these before moving on:

- [ ] Notebook runs cell-by-cell without errors
- [ ] Forecast chart renders (actual vs predicted)
- [ ] Model produces a numeric forecast for at least 1 future period
- [ ] Error metrics are logged (to baseline against later models)

---

## Phase 2 — Run rezacsedu (Production-Grade)

**Repo:** [rezacsedu/cash_liquidity_forecasting](https://github.com/rezacsedu/cash_liquidity_forecasting)

### Step 2.1 — Clone and install

```bash
git clone https://github.com/rezacsedu/cash_liquidity_forecasting
cd cash_liquidity_forecasting
pip install -r requirements.txt   # if exists, else install darts + prophet manually
jupyter notebook
```

### Step 2.2 — Understand the data

This repo uses **synthetic multi-account data** generated in code (no external dataset needed). The scenario: 100 bank accounts across a group of companies, all depositing net cash into a central account.

> This is close to a real corporate treasury setup — useful for demos even without real bank data.

### Step 2.3 — Run in stages

The project has 5 stages — run them in order:

| Stage | What it does | Watch for |
|---|---|---|
| **1. Data generation** | Creates synthetic cash flows with seasonality + inflation | Confirm the chart looks realistic (seasonal dips/peaks) |
| **2. Train/calibration split** | Splits data for conformal prediction intervals | Check split ratios make sense (e.g. 80/20) |
| **3. Model training** | Fits Prophet model | May take 1–3 min per account — expect a wait |
| **4. Conformity scoring** | Computes upper/lower forecast bounds | This gives the "best case / worst case" range |
| **5. Forecasting** | Generates 30-period ahead predictions | Output: forecast line + confidence band |

**Expected output:** Time-series chart showing:
- Historical cash position
- 30-day forward forecast
- Upper bound (best case) / Lower bound (worst case) bands

### Step 2.4 — Skip PySpark for now

The distributed PySpark stage is for scaling to thousands of accounts. Skip it in Phase 2 — run Prophet on a single account first to validate the forecast quality.

### Step 2.5 — Validate

- [ ] Synthetic data generates without errors
- [ ] Prophet forecast runs on at least 1 account
- [ ] Output chart shows forecast + confidence intervals
- [ ] Confidence bands are visible and sensible (not collapsed to a single line)
- [ ] 30-day forecast horizon matches the architecture's "30–90 day cash forecast" requirement

---

## Phase 3 — Connect to Real (or Realistic) Data

Once both repos run on sample data, swap in realistic data to make the demo meaningful.

### Option A — Use the CFO's real data (if available)
Export from ERP or accounting system:
- Monthly cash inflows/outflows (at minimum 12 months of history)
- Bank balances end-of-month
- AP/AR schedules

Format as CSV with columns: `date`, `inflow`, `outflow`, `balance`

### Option B — Simulate realistic company data (if real data not ready)
```python
import pandas as pd
import numpy as np

dates = pd.date_range("2023-01-01", periods=24, freq="ME")
np.random.seed(42)
df = pd.DataFrame({
    "date": dates,
    "inflow":  np.random.normal(500_000, 80_000, 24),   # revenue receipts
    "outflow": np.random.normal(430_000, 60_000, 24),   # supplier payments, payroll
})
df["balance"] = (df["inflow"] - df["outflow"]).cumsum() + 200_000  # starting cash
df.to_csv("company_cashflow.csv", index=False)
```

Plug `company_cashflow.csv` into either repo's data-loading cell.

---

## Phase 4 — Add a Shortfall Alert

Neither repo includes alerting out of the box. Add this after the forecast runs:

```python
SHORTFALL_THRESHOLD = 100_000   # minimum acceptable cash balance

forecast_df = ...  # output from model, columns: date, forecast_balance

shortfalls = forecast_df[forecast_df["forecast_balance"] < SHORTFALL_THRESHOLD]

if not shortfalls.empty:
    first_shortfall = shortfalls.iloc[0]
    print(f"⚠️  ALERT: Cash projected to drop below threshold on {first_shortfall['date'].date()}")
    print(f"   Projected balance: {first_shortfall['forecast_balance']:,.0f}")
else:
    print("✅  No cash shortfall projected in the forecast window.")
```

This mirrors the architecture's "Threshold check → Shortfall alert → CFO" flow.

---

## Phase 5 — Wrap in a Simple Dashboard (Optional)

If you want a demo-ready UI before building the full Streamlit dashboard:

```bash
pip install streamlit plotly
```

```python
# dashboard.py
import streamlit as st
import plotly.graph_objects as go

st.title("Cash Flow Forecast — Demo")

fig = go.Figure()
fig.add_trace(go.Scatter(x=hist_df["date"], y=hist_df["balance"], name="Actual"))
fig.add_trace(go.Scatter(x=forecast_df["date"], y=forecast_df["forecast_balance"],
                          name="Forecast", line=dict(dash="dash")))
fig.add_hline(y=SHORTFALL_THRESHOLD, line_color="red",
              annotation_text="Shortfall threshold")

st.plotly_chart(fig)

if not shortfalls.empty:
    st.error(f"⚠️ Cash shortfall projected on {first_shortfall['date'].date()}")
```

```bash
streamlit run dashboard.py
```

---

## Summary Checklist

| Step | Task | Status |
|---|---|---|
| Phase 0 | Install Python dependencies | ⬜ |
| Phase 1.1 | Clone + open Abrar2652 notebook | ⬜ |
| Phase 1.2 | Inspect data structure | ⬜ |
| Phase 1.3 | Run notebook end-to-end | ⬜ |
| Phase 1.4 | Validate forecast output | ⬜ |
| Phase 2.1 | Clone + install rezacsedu | ⬜ |
| Phase 2.3 | Run 5-stage pipeline (skip PySpark) | ⬜ |
| Phase 2.5 | Validate probabilistic forecast output | ⬜ |
| Phase 3 | Swap in real or simulated company data | ⬜ |
| Phase 4 | Add shortfall alert logic | ⬜ |
| Phase 5 | Wrap in Streamlit dashboard (optional) | ⬜ |

---

## Known Risks

| Risk | Mitigation |
|---|---|
| Prophet install fails on Windows | Use `conda install -c conda-forge prophet` instead of pip |
| Real ERP data not available | Use Option B synthetic data to unblock the demo |
| Abrar2652 notebook has missing dependencies | Run `pip install` for each ImportError as they appear — no requirements.txt in repo |
| Forecast quality is poor with < 12 months history | Minimum 12 months needed for seasonal decomposition; use synthetic 24-month data if short |

---

*Next: once Use Case #1 runs end-to-end, the same data pipeline feeds Use Case #2 (P&L Forecast) — minimal extra setup needed.*
