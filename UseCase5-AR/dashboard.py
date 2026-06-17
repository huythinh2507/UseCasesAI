"""
Streamlit dashboard — AI for AR (Use Case #5)
Run: streamlit run dashboard.py
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

st.set_page_config(page_title="AR Intelligence", layout="wide")

@st.cache_data
def load():
    risk       = pd.read_csv("output/customer_risk_scores.csv")
    collection = pd.read_csv("output/collection_priority.csv")
    open_inv   = pd.read_csv("output/open_invoices.csv", parse_dates=["issue_date","due_date","paid_date"])
    aging      = pd.read_csv("output/aging_summary.csv")
    customers  = pd.read_csv("data/customers.csv")
    invoices   = pd.read_csv("data/invoices.csv", parse_dates=["issue_date","due_date","paid_date"])
    return risk, collection, open_inv, aging, customers, invoices

risk, collection, open_inv, aging, customers, invoices = load()

# ── Header ────────────────────────────────────────────────────────────────────
st.title("🧾 AR Intelligence — Collections & Bad Debt")
st.caption("Use Case #5 — AI F&A Platform | Risk Scoring · Aging · Collection Priority")

# ── KPI cards ─────────────────────────────────────────────────────────────────
col1, col2, col3, col4, col5 = st.columns(5)

total_outstanding = open_inv["amount_outstanding"].sum()
overdue_amt       = open_inv[open_inv["days_overdue"] > 0]["amount_outstanding"].sum()
high_risk_count   = (risk["risk_tier"] == "High").sum()
high_risk_amt     = risk[risk["risk_tier"] == "High"]["current_outstanding"].sum()
dso_val           = (total_outstanding / invoices["amount"].sum()) * 730  # 24-month period

col1.metric("Total AR Outstanding", f"{total_outstanding:,.0f}")
col2.metric("Overdue Amount",       f"{overdue_amt:,.0f}",
            delta=f"{overdue_amt/total_outstanding*100:.0f}% of AR", delta_color="inverse")
col3.metric("High-Risk Customers",  high_risk_count,
            delta=f"{high_risk_amt:,.0f} at risk", delta_color="inverse")
col4.metric("DSO",                  f"{dso_val:.0f} days")
col5.metric("Customers to Chase",   len(collection[collection["risk_tier"]=="High"]))

st.divider()

tab1, tab2, tab3, tab4 = st.tabs(["AR Aging", "Risk Scoring", "Collection Priority", "Invoice Tracker"])

# ── Tab 1: AR Aging ───────────────────────────────────────────────────────────
with tab1:
    st.subheader("AR Aging Schedule")

    aging_order  = ["Current", "1-30 days", "31-60 days", "61-90 days", "90+ days"]
    aging_colors = {
        "Current":     "#22c55e",
        "1-30 days":   "#84cc16",
        "31-60 days":  "#f59e0b",
        "61-90 days":  "#f97316",
        "90+ days":    "#ef4444",
    }

    aging_plot = aging[aging["aging_bucket"].isin(aging_order)].copy()
    aging_plot["aging_bucket"] = pd.Categorical(aging_plot["aging_bucket"], categories=aging_order, ordered=True)
    aging_plot = aging_plot.sort_values("aging_bucket")

    col_a, col_b = st.columns([1, 1])
    with col_a:
        fig = px.bar(aging_plot, x="aging_bucket", y="outstanding",
                     color="aging_bucket", color_discrete_map=aging_colors,
                     title="Outstanding amount by aging bucket",
                     labels={"outstanding": "Amount", "aging_bucket": ""})
        fig.update_layout(showlegend=False, yaxis_tickformat=",.0f")
        st.plotly_chart(fig, use_container_width=True)

    with col_b:
        fig2 = px.pie(aging_plot, names="aging_bucket", values="outstanding",
                      color="aging_bucket", color_discrete_map=aging_colors,
                      title="AR breakdown by aging")
        fig2.update_traces(textinfo="label+percent")
        st.plotly_chart(fig2, use_container_width=True)

    st.subheader("Open Invoices Detail")
    bucket_filter = st.selectbox("Filter by aging bucket", ["All"] + aging_order)
    display_inv = open_inv.copy()
    if bucket_filter != "All":
        display_inv = display_inv[display_inv["aging_bucket"] == bucket_filter]

    display_inv = display_inv.merge(customers[["customer_id","customer_name","industry"]], on="customer_id")
    cols_show = ["invoice_id","customer_name","industry","due_date","amount","amount_outstanding","days_overdue","aging_bucket","status"]
    for c in ["amount","amount_outstanding"]:
        display_inv[c] = display_inv[c].map("{:,.0f}".format)
    st.dataframe(display_inv[cols_show].sort_values("days_overdue", ascending=False),
                 use_container_width=True, hide_index=True)

# ── Tab 2: Risk Scoring ───────────────────────────────────────────────────────
with tab2:
    st.subheader("Customer Bad Debt Risk Scores")

    tier_colors = {"High": "#ef4444", "Medium": "#f59e0b", "Low": "#22c55e"}

    col_a, col_b = st.columns([1, 1])
    with col_a:
        tier_summary = risk["risk_tier"].value_counts().reset_index()
        tier_summary.columns = ["risk_tier", "count"]
        fig = px.pie(tier_summary, names="risk_tier", values="count",
                     color="risk_tier", color_discrete_map=tier_colors,
                     title="Customers by risk tier")
        fig.update_traces(textinfo="label+value")
        st.plotly_chart(fig, use_container_width=True)

    with col_b:
        fig2 = px.histogram(risk, x="risk_score", nbins=20,
                            color_discrete_sequence=["#2563eb"],
                            title="Distribution of bad debt risk scores",
                            labels={"risk_score": "Risk Score (0-100)", "count": "# Customers"})
        fig2.add_vline(x=30, line_dash="dot", line_color="#f59e0b", annotation_text="Medium threshold")
        fig2.add_vline(x=60, line_dash="dot", line_color="#ef4444", annotation_text="High threshold")
        st.plotly_chart(fig2, use_container_width=True)

    st.subheader("Risk Score by Industry")
    ind_risk = risk.groupby("industry")["risk_score"].mean().reset_index().sort_values("risk_score", ascending=False)
    fig3 = px.bar(ind_risk, x="industry", y="risk_score",
                  color="risk_score", color_continuous_scale=["#22c55e","#f59e0b","#ef4444"],
                  title="Average risk score by industry",
                  labels={"risk_score": "Avg Risk Score", "industry": ""})
    fig3.update_layout(coloraxis_showscale=False)
    st.plotly_chart(fig3, use_container_width=True)

    st.subheader("All Customer Risk Scores")
    display_risk = risk[["customer_id","industry","region","risk_score","risk_tier",
                          "current_outstanding","avg_days_overdue","pct_paid_late"]].copy()
    display_risk["pct_paid_late"] = (display_risk["pct_paid_late"] * 100).round(1).astype(str) + "%"
    display_risk["current_outstanding"] = display_risk["current_outstanding"].map("{:,.0f}".format)
    display_risk = display_risk.sort_values("risk_score", ascending=False)
    st.dataframe(display_risk, use_container_width=True, hide_index=True)

# ── Tab 3: Collection Priority ────────────────────────────────────────────────
with tab3:
    st.subheader("Collection Priority List")
    st.caption("Priority = Outstanding Amount x Bad Debt Probability — focus effort where risk-weighted exposure is highest.")

    priority = collection.merge(customers[["customer_id","customer_name","industry","region","payment_terms"]], on="customer_id")
    priority = priority.sort_values("priority_score", ascending=False)

    tier_filter = st.radio("Show risk tier", ["All", "High", "Medium", "Low"], horizontal=True)
    if tier_filter != "All":
        priority = priority[priority["risk_tier"] == tier_filter]

    # Horizontal bar chart
    top15 = priority.head(15)
    fig = go.Figure(go.Bar(
        x=top15["priority_score"], y=top15["customer_name"],
        orientation="h",
        marker_color=top15["risk_tier"].map({"High":"#ef4444","Medium":"#f59e0b","Low":"#22c55e"}),
        text=top15["risk_tier"], textposition="inside"
    ))
    fig.update_layout(title="Top 15 customers by collection priority score",
                      xaxis_title="Priority Score", yaxis=dict(autorange="reversed"),
                      height=420, xaxis_tickformat=",.0f")
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Action List")
    if not priority.empty:
        total_at_risk = priority[priority["risk_tier"]=="High"]["current_outstanding"].sum()
        st.error(f"⚠️ High-risk customers have {total_at_risk:,.0f} outstanding — prioritize immediate contact.")

    display_col = priority[["customer_name","industry","region","current_outstanding",
                             "risk_score","risk_tier","priority_score","payment_terms"]].copy()
    display_col["current_outstanding"] = display_col["current_outstanding"].map("{:,.0f}".format)
    display_col["priority_score"]      = display_col["priority_score"].map("{:,.0f}".format)
    st.dataframe(display_col, use_container_width=True, hide_index=True)

# ── Tab 4: Invoice Tracker ────────────────────────────────────────────────────
with tab4:
    st.subheader("Invoice Tracker — Customer Detail")

    cust_list = sorted(customers["customer_name"].tolist())
    selected  = st.selectbox("Select customer", cust_list)
    cust_id   = customers[customers["customer_name"] == selected]["customer_id"].values[0]

    cust_inv = invoices[invoices["customer_id"] == cust_id].sort_values("due_date", ascending=False)
    cust_risk = risk[risk["customer_id"] == cust_id]

    if not cust_risk.empty:
        r = cust_risk.iloc[0]
        c1, c2, c3 = st.columns(3)
        c1.metric("Risk Score",      f"{r['risk_score']:.0f} / 100")
        c2.metric("Risk Tier",       r["risk_tier"])
        c3.metric("Outstanding",     f"{r['current_outstanding']:,.0f}")

    status_colors = {
        "Paid On Time": "#22c55e", "Paid Late": "#f59e0b",
        "Overdue": "#f97316", "Defaulted": "#ef4444", "Open": "#2563eb"
    }
    fig = px.scatter(cust_inv, x="due_date", y="amount",
                     color="status", color_discrete_map=status_colors,
                     size="amount", hover_data=["invoice_id","days_overdue"],
                     title=f"Invoice history — {selected}")
    fig.update_layout(height=300, yaxis_tickformat=",.0f")
    st.plotly_chart(fig, use_container_width=True)

    for c in ["amount","amount_paid","amount_outstanding"]:
        cust_inv[c] = cust_inv[c].map("{:,.0f}".format)
    st.dataframe(cust_inv[["invoice_id","issue_date","due_date","amount",
                             "amount_paid","amount_outstanding","days_overdue","status"]],
                 use_container_width=True, hide_index=True)
