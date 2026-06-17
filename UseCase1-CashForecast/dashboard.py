"""
Streamlit dashboard — Cash Visibility & Forecast (Use Case #1).
Run: streamlit run dashboard.py
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from prophet import Prophet
import warnings
warnings.filterwarnings("ignore")

st.set_page_config(page_title="Cash Flow Dashboard", layout="wide")

SHORTFALL_THRESHOLD = 200_000
FORECAST_MONTHS     = 6
TRAIN_MONTHS        = 18

# ── Sidebar controls ──────────────────────────────────────────────────────────
st.sidebar.title("⚙️ Settings")
threshold   = st.sidebar.number_input("Shortfall threshold", value=SHORTFALL_THRESHOLD, step=10_000)
fcast_months = st.sidebar.slider("Forecast horizon (months)", 3, 12, FORECAST_MONTHS)
train_months = st.sidebar.slider("Training months", 12, 22, TRAIN_MONTHS)

# ── Load & forecast ───────────────────────────────────────────────────────────
@st.cache_data
def load_and_forecast(train_months, fcast_months):
    df = pd.read_csv("data/cashflow_24m.csv", parse_dates=["date"])
    # Forecast net_cashflow (stationary) then integrate -> better accuracy
    prophet_df = df[["date", "net_cashflow"]].rename(columns={"date": "ds", "net_cashflow": "y"})

    train = prophet_df.iloc[:train_months]
    last_known_balance = df["balance"].iloc[train_months - 1]

    model = Prophet(
        yearly_seasonality=True,
        weekly_seasonality=False,
        daily_seasonality=False,
        interval_width=0.80,
        changepoint_prior_scale=0.3,
    )
    model.fit(train)

    holdout_periods = len(prophet_df) - train_months
    future = model.make_future_dataframe(periods=holdout_periods + fcast_months, freq="ME")
    forecast = model.predict(future)

    all_future = forecast[~forecast["ds"].isin(train["ds"])].copy()
    all_future["yhat_balance"]       = last_known_balance + all_future["yhat"].cumsum()
    all_future["yhat_lower_balance"] = last_known_balance + all_future["yhat_lower"].cumsum()
    all_future["yhat_upper_balance"] = last_known_balance + all_future["yhat_upper"].cumsum()

    return df, prophet_df, all_future

df, prophet_df, all_future = load_and_forecast(train_months, fcast_months)

future_only = all_future[~all_future["ds"].isin(prophet_df["ds"])][
    ["ds", "yhat_balance", "yhat_lower_balance", "yhat_upper_balance"]].copy()
future_only.columns = ["date", "forecast_balance", "lower_bound", "upper_bound"]

shortfalls = future_only[future_only["lower_bound"] < threshold]

# ── Header ────────────────────────────────────────────────────────────────────
st.title("💰 Cash Visibility & Forecast")
st.caption("Use Case #1 — AI F&A Platform | Synthetic data demo")

# ── KPI cards ─────────────────────────────────────────────────────────────────
col1, col2, col3, col4 = st.columns(4)

current_balance = df["balance"].iloc[-1]
next_balance    = future_only["forecast_balance"].iloc[0]
min_forecast    = future_only["lower_bound"].min()
months_safe     = (future_only["lower_bound"] >= threshold).sum()

col1.metric("Current Balance",   f"{current_balance:,.0f}")
col2.metric("Next Month (forecast)", f"{next_balance:,.0f}",
            delta=f"{next_balance - current_balance:+,.0f}")
col3.metric("Worst-case low",    f"{min_forecast:,.0f}",
            delta="⚠️ Below threshold" if min_forecast < threshold else "✅ Safe",
            delta_color="inverse")
col4.metric("Months above threshold", f"{months_safe} / {fcast_months}")

# ── Alert banner ──────────────────────────────────────────────────────────────
if not shortfalls.empty:
    first = shortfalls.iloc[0]
    st.error(
        f"⚠️ **Shortfall Alert:** Cash projected to drop below **{threshold:,}** "
        f"as early as **{first['date'].date()}**. "
        f"Forecast balance: **{first['forecast_balance']:,.0f}** "
        f"(lower bound: {first['lower_bound']:,.0f})"
    )
else:
    st.success(f"✅ No cash shortfall projected in the next {fcast_months} months.")

# ── Main chart ────────────────────────────────────────────────────────────────
st.subheader("Cash Balance — Actuals vs Forecast")

fig = go.Figure()

fig.add_trace(go.Scatter(
    x=df["date"], y=df["balance"],
    mode="lines+markers", name="Actual balance",
    line=dict(color="#2563eb", width=2),
    marker=dict(size=5)
))

fig.add_trace(go.Scatter(
    x=future_only["date"], y=future_only["forecast_balance"],
    mode="lines+markers", name="Forecast (base)",
    line=dict(color="#f59e0b", width=2, dash="dash"),
    marker=dict(size=6, symbol="square")
))

fig.add_trace(go.Scatter(
    x=pd.concat([future_only["date"], future_only["date"][::-1]]),
    y=pd.concat([future_only["upper_bound"], future_only["lower_bound"][::-1]]),
    fill="toself", fillcolor="rgba(245,158,11,0.15)",
    line=dict(color="rgba(0,0,0,0)"),
    name="80% confidence band"
))

fig.add_hline(
    y=threshold, line_dash="dot", line_color="red",
    annotation_text=f"Shortfall threshold ({threshold:,})",
    annotation_position="top right"
)

fig.add_vline(
    x=str(df["date"].iloc[-1].date()), line_dash="dash",
    line_color="gray", opacity=0.5,
    annotation_text=" Forecast →", annotation_position="top right"
)

fig.update_layout(
    height=450,
    xaxis_title="Date",
    yaxis_title="Cash Balance",
    yaxis_tickformat=",.0f",
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    hovermode="x unified"
)
st.plotly_chart(fig, use_container_width=True)

# ── Breakdown chart ───────────────────────────────────────────────────────────
st.subheader("Monthly Cash Inflow vs Outflow")

fig2 = go.Figure()
fig2.add_trace(go.Bar(x=df["date"], y=df["inflow"],  name="Inflow",  marker_color="#22c55e"))
fig2.add_trace(go.Bar(x=df["date"], y=df["outflow"], name="Outflow", marker_color="#ef4444"))
fig2.add_trace(go.Scatter(
    x=df["date"], y=df["net_cashflow"],
    mode="lines+markers", name="Net cash flow",
    line=dict(color="#8b5cf6", width=2)
))
fig2.update_layout(
    barmode="group", height=350,
    yaxis_tickformat=",.0f", hovermode="x unified"
)
st.plotly_chart(fig2, use_container_width=True)

# ── Forecast table ────────────────────────────────────────────────────────────
st.subheader(f"Forward Forecast — Next {fcast_months} Months")

display = future_only.copy()
display["date"] = display["date"].dt.strftime("%Y-%m")
display["status"] = display["lower_bound"].apply(
    lambda x: "⚠️ Risk" if x < threshold else "✅ Safe"
)
for col in ["forecast_balance", "lower_bound", "upper_bound"]:
    display[col] = display[col].map("{:,.0f}".format)

st.dataframe(
    display.rename(columns={
        "date": "Month", "forecast_balance": "Base Forecast",
        "lower_bound": "Worst Case", "upper_bound": "Best Case", "status": "Status"
    }),
    use_container_width=True, hide_index=True
)

# ── Outflow breakdown ──────────────────────────────────────────────────────────
with st.expander("📊 Outflow breakdown (last 6 months)"):
    breakdown = df[["date","payroll","suppliers","rent_utilities",
                     "loan_repayment","tax","capex","other_opex"]].tail(6)
    breakdown["date"] = breakdown["date"].dt.strftime("%Y-%m")
    st.dataframe(breakdown.set_index("date").map(lambda x: f"{x:,.0f}"),
                 use_container_width=True)
