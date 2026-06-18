"""
Generate synthetic AR data: 80 customers, 500 invoices over 24 months.
Simulates: payment history, overdue patterns, customer risk profiles.
"""

import pandas as pd
import numpy as np
from datetime import timedelta

SEED = 42
np.random.seed(SEED)

N_CUSTOMERS = 80
N_INVOICES  = 500
START_DATE  = pd.Timestamp("2024-01-01")
END_DATE    = pd.Timestamp("2025-12-31")
TODAY       = pd.Timestamp("2026-01-01")

industries = ["Retail", "Manufacturing", "Construction", "Logistics", "F&B", "Tech"]
regions    = ["North", "South", "Central", "East", "West"]

# Risk profile drives payment behaviour
risk_profiles = {
    "Low":    dict(prob_late=0.10, avg_delay=5,  std_delay=3,  prob_default=0.02),
    "Medium": dict(prob_late=0.35, avg_delay=20, std_delay=10, prob_default=0.08),
    "High":   dict(prob_late=0.65, avg_delay=45, std_delay=20, prob_default=0.20),
}

customers = []
for i in range(1, N_CUSTOMERS + 1):
    risk = np.random.choice(["Low", "Medium", "High"], p=[0.40, 0.40, 0.20])
    customers.append({
        "customer_id":    f"CUST-{i:03d}",
        "customer_name":  f"Company {i:03d}",
        "industry":       np.random.choice(industries),
        "region":         np.random.choice(regions),
        "credit_limit":   int(np.random.choice([50_000, 100_000, 200_000, 500_000])),
        "payment_terms":  int(np.random.choice([30, 45, 60, 90])),
        "risk_profile":   risk,
        "years_as_client": int(np.random.uniform(1, 10)),
    })

cust_df = pd.DataFrame(customers)

# Generate invoices
invoices = []
for i in range(N_INVOICES):
    cust   = cust_df.sample(1).iloc[0]
    prof   = risk_profiles[cust["risk_profile"]]
    amount = round(np.random.uniform(1_000, 80_000), 2)

    issue_date = START_DATE + timedelta(days=int(np.random.uniform(0, (END_DATE - START_DATE).days)))
    due_date   = issue_date + timedelta(days=int(cust["payment_terms"]))

    is_defaulted = np.random.rand() < prof["prob_default"]
    is_late      = np.random.rand() < prof["prob_late"]

    if is_defaulted:
        status       = "Defaulted"
        paid_date    = None
        days_overdue = max(0, (TODAY - due_date).days)
        amount_paid  = round(amount * np.random.uniform(0, 0.3), 2)
    elif due_date > TODAY:
        status       = "Open"
        paid_date    = None
        days_overdue = 0
        amount_paid  = 0.0
    elif is_late:
        delay        = int(np.random.normal(prof["avg_delay"], prof["std_delay"]))
        delay        = max(1, delay)
        paid_date    = due_date + timedelta(days=delay)
        if paid_date > TODAY:
            status       = "Overdue"
            paid_date    = None
            days_overdue = (TODAY - due_date).days
            amount_paid  = 0.0
        else:
            status       = "Paid Late"
            days_overdue = delay
            amount_paid  = amount
    else:
        paid_date    = due_date - timedelta(days=int(np.random.uniform(0, 5)))
        status       = "Paid On Time"
        days_overdue = 0
        amount_paid  = amount

    invoices.append({
        "invoice_id":    f"INV-{i+1:04d}",
        "customer_id":   cust["customer_id"],
        "issue_date":    issue_date,
        "due_date":      due_date,
        "amount":        amount,
        "amount_paid":   amount_paid,
        "amount_outstanding": round(amount - amount_paid, 2),
        "paid_date":     paid_date,
        "status":        status,
        "days_overdue":  days_overdue,
    })

inv_df = pd.DataFrame(invoices)

cust_df.to_csv("data/customers.csv", index=False)
inv_df.to_csv("data/invoices.csv", index=False)

# ── Promise-to-Pay log ────────────────────────────────────────────────────────
# Collectors log customer commitments — did the customer actually follow through?
# Low-risk customers keep ~90% of promises; high-risk keep ~35%
promise_keep_rate = {"Low": 0.90, "Medium": 0.60, "High": 0.35}

overdue_inv = inv_df[inv_df["status"].isin(["Overdue", "Defaulted"])].copy()
overdue_inv = overdue_inv.merge(cust_df[["customer_id", "risk_profile"]], on="customer_id")

p2p_records = []
for _, row in overdue_inv.iterrows():
    if np.random.rand() < 0.70:  # 70% of overdue invoices have a P2P logged
        promise_date = TODAY - timedelta(days=int(np.random.uniform(5, 30)))
        promised_by  = promise_date + timedelta(days=int(np.random.uniform(7, 21)))
        kept         = np.random.rand() < promise_keep_rate[row["risk_profile"]]
        p2p_records.append({
            "customer_id":       row["customer_id"],
            "invoice_id":        row["invoice_id"],
            "promise_date":      promise_date.date(),
            "promised_pay_date": promised_by.date(),
            "kept_promise":      int(kept),
            "notes":             "Customer committed to pay" if kept else "Broken promise — follow up required",
        })

p2p_df = pd.DataFrame(p2p_records)
p2p_df.to_csv("data/promise_to_pay.csv", index=False)

print(f"Generated {N_CUSTOMERS} customers and {N_INVOICES} invoices.")
print(f"Generated {len(p2p_df)} promise-to-pay records.")
print("\nInvoice status breakdown:")
print(inv_df["status"].value_counts())
print(f"\nTotal AR outstanding: {inv_df['amount_outstanding'].sum():,.0f}")
