"""
Synthetic multi-source data for Use Case #4 — Data Foundation.

Simulates the 3 heterogeneous sources named in the architecture doc:
- ERP/Accounting -> sales transactions (revenue + COGS per sale)
- Bank           -> bank feed (payroll, rent, utilities, supplier payments...)
- Excel          -> manually entered opex the finance team tracks by hand

24 months of history with a revenue growth trend + seasonality, so there's
a real pattern for Use Case #2's forecast model to learn from later.
"""

import numpy as np
import pandas as pd

np.random.seed(42)

MONTHS = 24
START = pd.Timestamp("2024-07-01")
dates = pd.date_range(START, periods=MONTHS, freq="MS")

# ── Source 1: ERP — sales transactions (revenue + COGS) ───────────────────────
erp_rows = []
base_monthly_sales = 1200
for i, month_start in enumerate(dates):
    growth = 1 + 0.02 * i                       # ~2%/month underlying growth
    seasonal = 1 + 0.15 * np.sin(2 * np.pi * i / 12)  # yearly seasonality
    n_sales = int(base_monthly_sales * growth * seasonal * np.random.uniform(0.92, 1.08))
    sale_dates = month_start + pd.to_timedelta(
        np.random.randint(0, 28, n_sales), unit="D"
    )
    unit_price = np.random.normal(450, 90, n_sales).clip(50)
    cogs_ratio = np.random.normal(0.42, 0.04, n_sales).clip(0.25, 0.6)
    for d, price, ratio in zip(sale_dates, unit_price, cogs_ratio):
        erp_rows.append(
            {
                "transaction_id": f"ERP{len(erp_rows)+1:06d}",
                "date": d.date().isoformat(),
                "customer": f"CUST{np.random.randint(1, 250):04d}",
                "product_category": np.random.choice(
                    ["Hardware", "Software", "Services", "Support"]
                ),
                "revenue_amount": round(price, 2),
                "cogs_amount": round(price * ratio, 2),
            }
        )
erp_df = pd.DataFrame(erp_rows)
erp_df.to_csv("data/erp_sales.csv", index=False)

# ── Source 2: Bank feed — operating expense line items ────────────────────────
bank_categories = {
    "Payroll": (180_000, 12_000),
    "Rent": (40_000, 1_000),
    "Utilities": (8_000, 1_500),
    "Supplier Payment": (60_000, 15_000),
    "Tax": (25_000, 4_000),
}
bank_rows = []
for i, month_start in enumerate(dates):
    growth = 1 + 0.015 * i
    for category, (mean, std) in bank_categories.items():
        amount = max(0, np.random.normal(mean * growth, std))
        bank_rows.append(
            {
                "txn_date": month_start.date().isoformat(),
                "description": f"{category} - {month_start.strftime('%b %Y')}",
                "category": category,
                "amount_out": round(amount, 2),
            }
        )
bank_df = pd.DataFrame(bank_rows)
bank_df.to_csv("data/bank_statements.csv", index=False)

# ── Source 3: Excel — manually tracked opex (marketing, admin, travel...) ─────
excel_categories = ["Marketing", "Admin", "Travel", "Insurance", "Software Licenses"]
excel_rows = []
for i, month_start in enumerate(dates):
    for category in excel_categories:
        amount = max(0, np.random.normal(15_000, 5_000))
        excel_rows.append(
            {
                "Month": month_start.strftime("%Y-%m"),
                "Expense Type": category,
                "Amount (USD)": round(amount, 2),
                "Entered By": np.random.choice(["finance_an", "finance_binh"]),
            }
        )
excel_df = pd.DataFrame(excel_rows)
excel_df.to_csv("data/manual_expenses.csv", index=False)

print(f"Generated {len(erp_df)} ERP sales rows  -> data/erp_sales.csv")
print(f"Generated {len(bank_df)} bank feed rows  -> data/bank_statements.csv")
print(f"Generated {len(excel_df)} manual expense rows -> data/manual_expenses.csv")
