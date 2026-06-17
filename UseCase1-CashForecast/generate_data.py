"""
Generate synthetic 24-month cash flow data for a mid-size company.
Simulates: monthly revenue receipts, supplier payments, payroll,
loan repayments, and starting cash balance.
"""

import pandas as pd
import numpy as np

SEED = 42
np.random.seed(SEED)

MONTHS = 24
START_DATE = "2024-01-01"
STARTING_BALANCE = 500_000

dates = pd.date_range(START_DATE, periods=MONTHS, freq="ME")

# Revenue: growing trend + Q4 seasonal spike + noise
trend = np.linspace(0, 100_000, MONTHS)
seasonality = 80_000 * np.sin(2 * np.pi * (dates.month - 3) / 12)
noise = np.random.normal(0, 30_000, MONTHS)
inflow_revenue = 600_000 + trend + seasonality + noise

# Other inflows: occasional loan drawdowns and customer advance payments
inflow_other = np.where(np.random.rand(MONTHS) > 0.85, np.random.uniform(50_000, 150_000, MONTHS), 0)

inflow = inflow_revenue + inflow_other

# Outflows
payroll        = np.random.normal(220_000, 10_000, MONTHS)
suppliers      = inflow_revenue * np.random.uniform(0.30, 0.40, MONTHS)
rent_utilities = np.full(MONTHS, 45_000) + np.random.normal(0, 2_000, MONTHS)
loan_repayment = np.full(MONTHS, 30_000)
tax            = np.where(dates.month.isin([3, 6, 9, 12]), np.random.uniform(40_000, 80_000, MONTHS), 0)
capex          = np.where(np.random.rand(MONTHS) > 0.90, np.random.uniform(50_000, 200_000, MONTHS), 0)
other_opex     = np.random.normal(20_000, 5_000, MONTHS)

outflow = payroll + suppliers + rent_utilities + loan_repayment + tax + capex + other_opex

net_cashflow = inflow - outflow
balance = np.zeros(MONTHS)
balance[0] = STARTING_BALANCE + net_cashflow[0]
for i in range(1, MONTHS):
    balance[i] = balance[i - 1] + net_cashflow[i]

df = pd.DataFrame({
    "date":            dates,
    "inflow":          inflow.round(2),
    "inflow_revenue":  inflow_revenue.round(2),
    "inflow_other":    inflow_other.round(2),
    "outflow":         outflow.round(2),
    "payroll":         payroll.round(2),
    "suppliers":       suppliers.round(2),
    "rent_utilities":  rent_utilities.round(2),
    "loan_repayment":  loan_repayment.round(2),
    "tax":             tax.round(2),
    "capex":           capex.round(2),
    "other_opex":      other_opex.round(2),
    "net_cashflow":    net_cashflow.round(2),
    "balance":         balance.round(2),
})

df.to_csv("data/cashflow_24m.csv", index=False)
print(f"Generated {MONTHS} months of synthetic cash flow data.")
print(df[["date", "inflow", "outflow", "net_cashflow", "balance"]].to_string(index=False))
