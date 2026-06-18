"""
Use Case #2 — P&L Rolling Forecast dashboard.
Shows actual P&L history (from Use Case #4's warehouse) plus the
6-month forward forecast under best/base/worst scenarios.
"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="P&L Rolling Forecast", page_icon="📈", layout="wide")

st.title("P&L Rolling Forecast — Best / Base / Worst")
st.caption("Forecast built on top of Use Case #4's consolidated warehouse")

actuals = pd.read_csv("../UseCase4-DataFoundation/output/warehouse_monthly.csv")
forecast = pd.read_csv("output/pnl_forecast_6m.csv")

# ── KPI cards ───────────────────────────────────────────────────────────────
col1, col2, col3 = st.columns(3)
col1.metric("Next month (base)", f"${forecast['net_income'].iloc[0]:,.0f}",
            f"vs last actual ${actuals['net_income'].iloc[-1]:,.0f}")
col2.metric("6-month base total", f"${forecast['net_income'].sum():,.0f}")
col3.metric("Worst-case 6-month total", f"${forecast['net_income_worst'].sum():,.0f}")

st.divider()

# ── Chart: actuals + 3 scenario lines ──────────────────────────────────────
fig = go.Figure()
fig.add_trace(go.Scatter(x=actuals["period"], y=actuals["net_income"],
                          name="Actual", mode="lines+markers", line=dict(color="#2563eb", width=3)))
fig.add_trace(go.Scatter(x=forecast["period"], y=forecast["net_income_best"],
                          name="Best case", mode="lines+markers", line=dict(color="#16a34a", dash="dash")))
fig.add_trace(go.Scatter(x=forecast["period"], y=forecast["net_income"],
                          name="Base case", mode="lines+markers", line=dict(color="#f59e0b", dash="dash")))
fig.add_trace(go.Scatter(x=forecast["period"], y=forecast["net_income_worst"],
                          name="Worst case", mode="lines+markers", line=dict(color="#dc2626", dash="dash")))
fig.add_hline(y=0, line_color="gray", line_dash="dot")
fig.update_layout(title="Net Income — Actual vs 6-Month Forecast", height=500,
                   xaxis_title="Period", yaxis_title="Net Income")
st.plotly_chart(fig, use_container_width=True)

st.divider()

col1, col2 = st.columns(2)
with col1:
    st.subheader("Forecast Detail")
    st.dataframe(forecast, use_container_width=True)
with col2:
    st.subheader("Historical Actuals")
    st.dataframe(actuals, use_container_width=True)
