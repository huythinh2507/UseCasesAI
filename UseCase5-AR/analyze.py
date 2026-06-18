"""
AR Intelligence — Use Case #5
1. AR aging buckets (current / 1-30 / 31-60 / 61-90 / 90+ days overdue)
2. Bad debt risk scoring per customer (ML: Random Forest)
3. Collection priority list
4. DSO calculation
"""

import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
from sklearn.preprocessing import LabelEncoder
import warnings
warnings.filterwarnings("ignore")

TODAY = pd.Timestamp("2026-01-01")

# ── Load data ─────────────────────────────────────────────────────────────────
cust_df = pd.read_csv("data/customers.csv")
inv_df  = pd.read_csv("data/invoices.csv", parse_dates=["issue_date", "due_date", "paid_date"])
p2p_df  = pd.read_csv("data/promise_to_pay.csv")

# ── 1. AR Aging Buckets ───────────────────────────────────────────────────────
open_inv = inv_df[inv_df["status"].isin(["Open", "Overdue", "Defaulted"])].copy()

def aging_bucket(days):
    if days == 0:     return "Current"
    elif days <= 30:  return "1-30 days"
    elif days <= 60:  return "31-60 days"
    elif days <= 90:  return "61-90 days"
    else:             return "90+ days"

open_inv["aging_bucket"] = open_inv["days_overdue"].apply(aging_bucket)

aging_order = ["Current", "1-30 days", "31-60 days", "61-90 days", "90+ days"]
aging_summary = (
    open_inv.groupby("aging_bucket")
    .agg(invoice_count=("invoice_id","count"), outstanding=("amount_outstanding","sum"))
    .reindex(aging_order)
)

print("=== 1. AR Aging Summary ===")
print(aging_summary)
print(f"\nTotal outstanding: {open_inv['amount_outstanding'].sum():,.0f}")

# ── 2. Customer-level features for ML ─────────────────────────────────────────
paid = inv_df[inv_df["status"].isin(["Paid On Time", "Paid Late", "Defaulted"])].copy()

cust_features = paid.groupby("customer_id").agg(
    total_invoices      =("invoice_id",        "count"),
    total_billed        =("amount",            "sum"),
    avg_invoice_amount  =("amount",            "mean"),
    pct_paid_late       =("status",            lambda x: (x == "Paid Late").mean()),
    pct_defaulted       =("status",            lambda x: (x == "Defaulted").mean()),
    avg_days_overdue    =("days_overdue",       "mean"),
    max_days_overdue    =("days_overdue",       "max"),
).reset_index()

cust_features = cust_features.merge(
    cust_df[["customer_id","payment_terms","years_as_client","credit_limit","industry","region","risk_profile"]],
    on="customer_id"
)

# Current outstanding per customer
outstanding = open_inv.groupby("customer_id")["amount_outstanding"].sum().reset_index()
outstanding.columns = ["customer_id", "current_outstanding"]
cust_features = cust_features.merge(outstanding, on="customer_id", how="left").fillna({"current_outstanding": 0})

# ── Promise-to-pay follow-through rate as ML feature ──────────────────────────
p2p_stats = p2p_df.groupby("customer_id").agg(
    p2p_total=("kept_promise", "count"),
    p2p_kept=("kept_promise", "sum"),
).reset_index()
p2p_stats["p2p_keep_rate"] = (p2p_stats["p2p_kept"] / p2p_stats["p2p_total"]).round(3)
cust_features = cust_features.merge(p2p_stats[["customer_id", "p2p_keep_rate"]], on="customer_id", how="left")
cust_features["p2p_keep_rate"] = cust_features["p2p_keep_rate"].fillna(0.75)  # default for no history

# Label: bad debt = had any default
cust_features["bad_debt_label"] = (cust_features["pct_defaulted"] > 0).astype(int)

# ── 3. Train Random Forest classifier ────────────────────────────────────────
le_ind = LabelEncoder()
le_reg = LabelEncoder()
cust_features["industry_enc"] = le_ind.fit_transform(cust_features["industry"])
cust_features["region_enc"]   = le_reg.fit_transform(cust_features["region"])

features = ["total_invoices","avg_invoice_amount","pct_paid_late","avg_days_overdue",
            "max_days_overdue","payment_terms","years_as_client","credit_limit",
            "industry_enc","region_enc","p2p_keep_rate"]

X = cust_features[features]
y = cust_features["bad_debt_label"]

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42, stratify=y)

clf = RandomForestClassifier(n_estimators=100, random_state=42, class_weight="balanced")
clf.fit(X_train, y_train)

y_pred = clf.predict(X_test)
print("\n=== 2. Bad Debt Prediction Model (Random Forest) ===")
print(classification_report(y_test, y_pred, target_names=["No Bad Debt", "Bad Debt"]))

# Risk score (probability of bad debt)
cust_features["bad_debt_prob"] = clf.predict_proba(X[features])[:, 1]
cust_features["risk_score"]    = (cust_features["bad_debt_prob"] * 100).round(1)

def risk_tier(prob):
    if prob >= 0.60: return "High"
    elif prob >= 0.30: return "Medium"
    else: return "Low"

cust_features["risk_tier"] = cust_features["bad_debt_prob"].apply(risk_tier)

print("\n=== 3. Risk Tier Distribution ===")
print(cust_features["risk_tier"].value_counts())

# ── Feature importance ────────────────────────────────────────────────────────
feat_imp = pd.DataFrame({
    "feature":    features,
    "importance": clf.feature_importances_
}).sort_values("importance", ascending=False)
feat_imp["pct"] = (feat_imp["importance"] * 100).round(1)
print("\n=== 3a. Feature Importance (what drives the risk score) ===")
print(feat_imp.to_string(index=False))

# ── 4. Collection Priority List + Suggested Action ────────────────────────────
# Priority score = outstanding amount × risk probability
collection = cust_features[cust_features["current_outstanding"] > 0].copy()
collection["priority_score"] = (collection["current_outstanding"] * collection["bad_debt_prob"]).round(0)
collection = collection.sort_values("priority_score", ascending=False)

# Merge max days overdue per customer from open invoices
max_overdue = open_inv.groupby("customer_id")["days_overdue"].max().reset_index()
max_overdue.columns = ["customer_id", "max_open_days_overdue"]
collection = collection.merge(max_overdue, on="customer_id", how="left")
collection["max_open_days_overdue"] = collection["max_open_days_overdue"].fillna(0)

def suggested_action(row):
    d = row["max_open_days_overdue"]
    t = row["risk_tier"]
    if d == 0:
        return "Send payment reminder email"
    elif d <= 30 and t == "Low":
        return "Send first overdue notice"
    elif d <= 30 and t in ("Medium", "High"):
        return "Phone call + email — request payment plan"
    elif d <= 60:
        return "Escalate to senior collector"
    elif d <= 90 and t == "High":
        return "Issue formal demand letter"
    else:
        return "Refer to collections agency / legal"

collection["suggested_action"] = collection.apply(suggested_action, axis=1)

def email_draft(row):
    name  = row.get("customer_id", "Customer")
    days  = int(row["max_open_days_overdue"])
    amt   = row["current_outstanding"]
    tier  = row["risk_tier"]
    if days == 0:
        return (f"Subject: Payment Reminder\n\nDear {name},\n\n"
                f"This is a friendly reminder that your invoice of ${amt:,.0f} is due soon. "
                f"Please arrange payment at your earliest convenience.\n\nThank you.")
    elif days <= 30:
        return (f"Subject: Overdue Invoice — Action Required\n\nDear {name},\n\n"
                f"Your account has an outstanding balance of ${amt:,.0f}, now {days} days overdue. "
                f"Please make payment immediately or contact us to discuss a payment plan.\n\nRegards.")
    elif days <= 60:
        return (f"Subject: URGENT — Overdue Balance {days} Days\n\nDear {name},\n\n"
                f"Despite our previous notices, ${amt:,.0f} remains unpaid ({days} days overdue). "
                f"A senior account manager will contact you within 24 hours. "
                f"Failure to respond may result in suspension of credit terms.\n\nRegards.")
    else:
        return (f"Subject: FINAL NOTICE — Legal Action Pending\n\nDear {name},\n\n"
                f"Your outstanding balance of ${amt:,.0f} is now {days} days overdue. "
                f"This is your final notice before we refer your account to our collections department. "
                f"Contact us within 48 hours to avoid further action.\n\nRegards.")

collection["email_draft"] = collection.apply(email_draft, axis=1)

print(f"\n=== 4. Collection Priority List (top 10 of {len(collection)}) ===")
print(collection[["customer_id","current_outstanding","risk_score","risk_tier","priority_score",
                   "avg_days_overdue","pct_paid_late"]].head(10).to_string(index=False))

# ── 5. DSO Calculation ────────────────────────────────────────────────────────
# DSO = (Total AR outstanding / Total credit sales) × days in period
period_days   = (TODAY - pd.Timestamp("2024-01-01")).days
total_sales   = inv_df["amount"].sum()
total_ar      = open_inv["amount_outstanding"].sum()
dso           = (total_ar / total_sales) * period_days

print(f"\n=== 5. DSO (Days Sales Outstanding) ===")
print(f"   Total credit sales : {total_sales:>15,.0f}")
print(f"   Total AR outstanding: {total_ar:>14,.0f}")
print(f"   DSO                : {dso:>14.1f} days")

# ── Save outputs ──────────────────────────────────────────────────────────────
cust_features.to_csv("output/customer_risk_scores.csv", index=False)
collection[["customer_id","current_outstanding","risk_score","risk_tier","priority_score",
            "max_open_days_overdue","suggested_action","email_draft","p2p_keep_rate"]]\
    .to_csv("output/collection_priority.csv", index=False)
open_inv.to_csv("output/open_invoices.csv", index=False)
aging_summary.reset_index().to_csv("output/aging_summary.csv", index=False)
feat_imp.to_csv("output/feature_importance.csv", index=False)
p2p_df.to_csv("output/promise_to_pay.csv", index=False)

print("\nOutputs saved to output/")
