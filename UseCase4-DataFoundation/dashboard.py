"""
Use Case #4 — Data Foundation dashboard.
Shows the 3 raw sources side by side, then the consolidated single
source of truth (warehouse_monthly.csv) that Use Case #2 builds on.
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Data Foundation Dashboard", page_icon="🏗️", layout="wide")

st.title("Data Foundation — Single Source of Truth")
st.caption("Consolidates ERP, Bank, and Excel sources into one clean monthly view")

warehouse = pd.read_csv("output/warehouse_monthly.csv")

# ── KPI cards ───────────────────────────────────────────────────────────────
col1, col2, col3, col4 = st.columns(4)
col1.metric("Months consolidated", len(warehouse))
col2.metric("Total revenue", f"${warehouse['revenue'].sum():,.0f}")
col3.metric("Total net income", f"${warehouse['net_income'].sum():,.0f}")
col4.metric("Avg net margin", f"{(warehouse['net_income'].sum() / warehouse['revenue'].sum() * 100):.1f}%")

st.divider()

# ── Consolidated trend ─────────────────────────────────────────────────────
st.subheader("Consolidated Monthly P&L (the warehouse output)")
fig = go.Figure()
fig.add_trace(go.Bar(x=warehouse["period"], y=warehouse["revenue"], name="Revenue"))
fig.add_trace(go.Bar(x=warehouse["period"], y=-warehouse["cogs"], name="COGS"))
fig.add_trace(go.Bar(x=warehouse["period"], y=-warehouse["opex"], name="Opex"))
fig.add_trace(go.Scatter(x=warehouse["period"], y=warehouse["net_income"], name="Net Income",
                          mode="lines+markers", line=dict(color="black", width=3)))
fig.update_layout(barmode="relative", height=450)
st.plotly_chart(fig, use_container_width=True)

st.divider()

# ── Raw sources (proof they're heterogeneous before standardization) ────────
st.subheader("Raw Sources Before Consolidation")
tab1, tab2, tab3 = st.tabs(["ERP (sales)", "Bank feed", "Excel (manual opex)"])

with tab1:
    erp = pd.read_csv("data/erp_sales.csv")
    st.caption(f"{len(erp):,} transaction-level rows — schema: transaction_id, date, customer, product_category, revenue_amount, cogs_amount")
    st.dataframe(erp.head(20), use_container_width=True)

with tab2:
    bank = pd.read_csv("data/bank_statements.csv")
    st.caption(f"{len(bank):,} bank feed rows — schema: txn_date, description, category, amount_out")
    st.dataframe(bank.head(20), use_container_width=True)
    cat_totals = bank.groupby("category")["amount_out"].sum().sort_values(ascending=False)
    st.plotly_chart(px.bar(cat_totals, title="Total by bank category"), use_container_width=True)

with tab3:
    excel = pd.read_csv("data/manual_expenses.csv")
    st.caption(f"{len(excel):,} manually entered rows — schema: Month, Expense Type, Amount (USD), Entered By")
    st.dataframe(excel.head(20), use_container_width=True)

st.divider()
st.subheader("Consolidated Warehouse Table")
st.dataframe(warehouse, use_container_width=True)
