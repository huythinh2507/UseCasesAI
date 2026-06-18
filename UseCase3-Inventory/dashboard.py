"""
Streamlit dashboard — Inventory Intelligence (Use Case #3)
Run: streamlit run dashboard.py
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px

st.set_page_config(page_title="Inventory Intelligence", layout="wide")

# ── Load outputs ──────────────────────────────────────────────────────────────
@st.cache_data
def load():
    inventory  = pd.read_csv("output/inventory_analysis.csv")
    reorder    = pd.read_csv("output/purchase_recommendations.csv")
    dead       = pd.read_csv("output/dead_stock.csv")
    sales      = pd.read_csv("data/sales_history.csv", parse_dates=["date"])
    suppliers  = pd.read_csv("output/supplier_scorecard.csv")
    return inventory, reorder, dead, sales, suppliers

inventory, reorder, dead, sales, suppliers = load()

# ── Header ────────────────────────────────────────────────────────────────────
st.title("📦 Inventory Intelligence")
st.caption("Use Case #3 — AI F&A Platform | Aging · MOQ · Optimization")

# ── KPI cards ─────────────────────────────────────────────────────────────────
col1, col2, col3, col4 = st.columns(4)
total_skus      = len(inventory)
overstock_count = (inventory["stock_status"] == "Overstock").sum()
reorder_count   = (inventory["stock_status"] == "Reorder Now").sum()
dead_value      = dead["stock_value"].sum()
total_value     = inventory["stock_value"].sum()

col1.metric("Total SKUs",         total_skus)
col2.metric("Overstock SKUs",     overstock_count,
            delta=f"{overstock_count/total_skus*100:.0f}% of catalog", delta_color="inverse")
col3.metric("Need Reorder",       reorder_count,
            delta=f"{reorder['order_value'].sum():,.0f} order value", delta_color="inverse")
col4.metric("Dead Stock Value",   f"{dead_value:,.0f}",
            delta=f"{dead_value/total_value*100:.1f}% of total inventory", delta_color="inverse")

st.divider()

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4, tab5 = st.tabs(["ABC Classification", "Aging Analysis", "Stock Status", "Purchase Recommendations", "Supplier Scorecard"])

# ── Tab 1: ABC Classification ─────────────────────────────────────────────────
with tab1:
    st.subheader("ABC Classification — Revenue Contribution")

    abc_summary = (
        inventory.groupby("abc_class")
        .agg(sku_count=("sku_id", "count"), total_value=("stock_value", "sum"))
        .reset_index()
    )

    col_a, col_b = st.columns([1, 1])
    with col_a:
        fig = px.pie(abc_summary, names="abc_class", values="sku_count",
                     color="abc_class",
                     color_discrete_map={"A": "#2563eb", "B": "#f59e0b", "C": "#d1d5db"},
                     title="SKU count by ABC class")
        fig.update_traces(textinfo="label+percent")
        st.plotly_chart(fig, use_container_width=True)

    with col_b:
        fig2 = px.bar(abc_summary, x="abc_class", y="total_value",
                      color="abc_class",
                      color_discrete_map={"A": "#2563eb", "B": "#f59e0b", "C": "#d1d5db"},
                      title="Stock value by ABC class",
                      labels={"total_value": "Stock Value", "abc_class": "Class"})
        fig2.update_layout(yaxis_tickformat=",.0f", showlegend=False)
        st.plotly_chart(fig2, use_container_width=True)

    st.caption("A = top 70% revenue | B = next 20% | C = bottom 10%")

# ── Tab 2: Aging Analysis ─────────────────────────────────────────────────────
with tab2:
    st.subheader("Inventory Aging — Days on Hand")

    aging_order = ["Fresh (<30 days)", "Normal (30-60 days)", "Slow-moving (60-90 days)", "Dead stock (>90 days)"]
    aging_colors = {"Fresh (<30 days)": "#22c55e", "Normal (30-60 days)": "#f59e0b",
                    "Slow-moving (60-90 days)": "#f97316", "Dead stock (>90 days)": "#ef4444"}

    aging_summary = (
        inventory.groupby("aging_bucket")
        .agg(sku_count=("sku_id", "count"), total_value=("stock_value", "sum"))
        .reindex(aging_order).reset_index()
    )

    col_a, col_b = st.columns([1, 1])
    with col_a:
        fig = px.bar(aging_summary, x="aging_bucket", y="sku_count",
                     color="aging_bucket", color_discrete_map=aging_colors,
                     title="SKU count by aging bucket",
                     labels={"sku_count": "# SKUs", "aging_bucket": ""})
        fig.update_layout(showlegend=False, xaxis_tickangle=-20)
        st.plotly_chart(fig, use_container_width=True)

    with col_b:
        fig2 = px.bar(aging_summary, x="aging_bucket", y="total_value",
                      color="aging_bucket", color_discrete_map=aging_colors,
                      title="Stock value by aging bucket",
                      labels={"total_value": "Value", "aging_bucket": ""})
        fig2.update_layout(showlegend=False, yaxis_tickformat=",.0f", xaxis_tickangle=-20)
        st.plotly_chart(fig2, use_container_width=True)

    st.subheader("Dead Stock Detail — with Markdown Recommendations")
    if not dead.empty:
        total_recovery = dead["recovery_value"].sum() if "recovery_value" in dead.columns else 0
        st.error(
            f"⚠️ {len(dead)} SKUs with dead stock — locked value: {dead['stock_value'].sum():,.0f} "
            f"| Est. recovery via markdown: {total_recovery:,.0f}"
        )
        display_dead = dead[["sku_id", "sku_name", "category", "closing_stock",
                              "stock_value", "days_on_hand",
                              "markdown_pct", "markdown_price", "recovery_value",
                              "carrying_cost_30d"]].copy() if "markdown_pct" in dead.columns else \
                       dead[["sku_id", "sku_name", "category", "closing_stock",
                              "unit_cost", "stock_value", "days_on_hand"]].copy()
        for col in ["stock_value", "recovery_value", "carrying_cost_30d", "markdown_price", "unit_cost"]:
            if col in display_dead.columns:
                display_dead[col] = display_dead[col].map("{:,.0f}".format)
        if "markdown_pct" in display_dead.columns:
            display_dead["markdown_pct"] = display_dead["markdown_pct"].astype(str) + "%"
        st.dataframe(display_dead, use_container_width=True, hide_index=True)
        st.caption("Markdown % starts at 10% after 90 days, scales to 50% at 270+ days to clear stock before carrying costs compound.")
    else:
        st.success("No dead stock detected.")

# ── Tab 3: Stock Status ───────────────────────────────────────────────────────
with tab3:
    st.subheader("Stock Status — Overstock / Normal / Understock / Reorder")

    status_colors = {
        "Overstock":    "#f59e0b",
        "Normal":       "#22c55e",
        "Understock":   "#f97316",
        "Reorder Now":  "#ef4444",
    }

    status_summary = inventory["stock_status"].value_counts().reset_index()
    status_summary.columns = ["status", "count"]

    fig = px.bar(status_summary, x="status", y="count",
                 color="status", color_discrete_map=status_colors,
                 title="SKU count by stock status",
                 labels={"count": "# SKUs", "status": ""})
    fig.update_layout(showlegend=False)
    st.plotly_chart(fig, use_container_width=True)

    # Scatter: months of stock vs stock value, colored by status
    fig2 = px.scatter(
        inventory, x="months_of_stock", y="stock_value",
        color="stock_status", color_discrete_map=status_colors,
        hover_data=["sku_id", "sku_name", "category"],
        title="Months of stock vs Stock value (each dot = 1 SKU)",
        labels={"months_of_stock": "Months of Stock on Hand", "stock_value": "Stock Value"}
    )
    fig2.add_vline(x=0.5, line_dash="dot", line_color="red",    annotation_text="Understock threshold")
    fig2.add_vline(x=3.0, line_dash="dot", line_color="#f59e0b", annotation_text="Overstock threshold")
    fig2.update_layout(yaxis_tickformat=",.0f")
    st.plotly_chart(fig2, use_container_width=True)

    # Monthly demand trend for selected SKU
    st.subheader("Demand Trend — Individual SKU")
    sku_list = sorted(inventory["sku_id"].tolist())
    selected_sku = st.selectbox("Select SKU", sku_list)
    sku_sales = sales[sales["sku_id"] == selected_sku]
    fig3 = go.Figure()
    fig3.add_trace(go.Bar(x=sku_sales["date"], y=sku_sales["demand"],
                          name="Monthly demand", marker_color="#2563eb"))
    fig3.update_layout(title=f"Monthly demand — {selected_sku}",
                       yaxis_title="Units", xaxis_title="Month", height=300)
    st.plotly_chart(fig3, use_container_width=True)

# ── Tab 4: Purchase Recommendations ──────────────────────────────────────────
with tab4:
    st.subheader("Purchase Recommendations")

    if reorder.empty:
        st.success("No reorders needed at this time.")
    else:
        st.warning(f"⚠️ {len(reorder)} SKUs need reordering — total order value: {reorder['order_value'].sum():,.0f}")

        # Group by supplier
        by_supplier = (
            reorder.groupby("supplier")
            .agg(sku_count=("sku_id", "count"), total_order_value=("order_value", "sum"))
            .reset_index().sort_values("total_order_value", ascending=False)
        )

        col_a, col_b = st.columns([1, 2])
        with col_a:
            fig = px.pie(by_supplier, names="supplier", values="total_order_value",
                         title="Order value by supplier")
            fig.update_traces(textinfo="label+percent")
            st.plotly_chart(fig, use_container_width=True)

        with col_b:
            display_reorder = reorder[["sku_id", "sku_name", "supplier",
                                       "closing_stock", "reorder_point",
                                       "order_qty", "unit_cost", "order_value",
                                       "lead_time_days"]].copy()
            for col in ["unit_cost", "order_value"]:
                display_reorder[col] = display_reorder[col].map("{:,.0f}".format)
            st.dataframe(display_reorder, use_container_width=True, hide_index=True)

# ── Tab 5: Supplier Scorecard ─────────────────────────────────────────────────
with tab5:
    st.subheader("Supplier Reliability Scorecard — Dynamic Safety Stock Impact")
    st.caption("Unreliable suppliers require higher safety stock buffers, locking up more working capital.")

    rel_colors = {"Supplier A": "#22c55e", "Supplier B": "#f59e0b",
                  "Supplier C": "#ef4444", "Supplier D": "#3b82f6"}

    col_a, col_b = st.columns([1, 1])

    with col_a:
        fig = px.bar(
            suppliers.sort_values("reliability_score", ascending=True),
            x="reliability_score", y="supplier", orientation="h",
            color="supplier", color_discrete_map=rel_colors,
            title="Reliability Score (on-time % × fill rate %)",
            labels={"reliability_score": "Score", "supplier": ""},
            text="reliability_score",
        )
        fig.update_traces(texttemplate="%{text:.0%}", textposition="outside")
        fig.update_layout(showlegend=False, xaxis_tickformat=".0%", xaxis_range=[0, 1.1])
        st.plotly_chart(fig, use_container_width=True)

    with col_b:
        fig2 = px.bar(
            suppliers.sort_values("safety_stock_multiplier", ascending=False),
            x="safety_stock_multiplier", y="supplier", orientation="h",
            color="supplier", color_discrete_map=rel_colors,
            title="Safety Stock Multiplier (1.0 = ideal, higher = more buffer needed)",
            labels={"safety_stock_multiplier": "Multiplier", "supplier": ""},
            text="safety_stock_multiplier",
        )
        fig2.update_traces(texttemplate="%{text:.2f}x", textposition="outside")
        fig2.update_layout(showlegend=False, xaxis_range=[0, 2.1])
        st.plotly_chart(fig2, use_container_width=True)

    st.subheader("Scorecard Detail")
    display_sup = suppliers.copy()
    display_sup["on_time_pct"]   = display_sup["on_time_pct"].map("{:.0%}".format)
    display_sup["fill_rate_pct"] = display_sup["fill_rate_pct"].map("{:.0%}".format)
    display_sup["reliability_score"] = display_sup["reliability_score"].map("{:.1%}".format)
    display_sup["safety_stock_multiplier"] = display_sup["safety_stock_multiplier"].map("{:.2f}x".format)
    st.dataframe(display_sup, use_container_width=True, hide_index=True)

    st.info(
        "**Lesson from Blue Yonder:** Safety stock is not static — "
        "a supplier with 96% on-time delivery needs far less buffer than one at 72%. "
        "Improving Supplier C's on-time rate from 72% to 90% would reduce its safety stock by ~20%, "
        "freeing up working capital across all SKUs it supplies."
    )
