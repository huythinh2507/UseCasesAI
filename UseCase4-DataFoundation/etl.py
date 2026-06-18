"""
ETL — Use Case #4 — Data Foundation.

Ingests 3 heterogeneous sources (ERP, Bank, Excel — each with its own date
column name and schema), standardizes them, and consolidates into ONE
monthly warehouse table: the "single source of truth" the architecture
doc calls for. This table is what Use Case #2 reads to do its forecast.
"""

import pandas as pd

# ── Extract: each source has a different shape on purpose ─────────────────────
erp = pd.read_csv("data/erp_sales.csv", parse_dates=["date"])
bank = pd.read_csv("data/bank_statements.csv", parse_dates=["txn_date"])
excel = pd.read_csv("data/manual_expenses.csv")

# ── Transform: standardize each source to a common "period" key ──────────────
erp["period"] = erp["date"].dt.to_period("M").astype(str)
bank["period"] = bank["txn_date"].dt.to_period("M").astype(str)
excel["period"] = pd.to_datetime(excel["Month"], format="%Y-%m").dt.to_period("M").astype(str)

# ERP -> monthly revenue + COGS
monthly_erp = erp.groupby("period").agg(
    revenue=("revenue_amount", "sum"),
    cogs=("cogs_amount", "sum"),
)

# Bank -> monthly opex (everything except supplier payments, which are
# already counted as COGS via the ERP source — avoid double counting)
bank_opex = bank[bank["category"] != "Supplier Payment"]
monthly_bank_opex = bank_opex.groupby("period")["amount_out"].sum().rename("bank_opex")

# Excel -> monthly opex (marketing/admin/travel tracked manually)
monthly_excel_opex = excel.groupby("period")["Amount (USD)"].sum().rename("excel_opex")

# ── Load: consolidate into the single warehouse table ──────────────────────────
warehouse = (
    monthly_erp.join(monthly_bank_opex, how="left")
    .join(monthly_excel_opex, how="left")
    .fillna(0)
)
warehouse["opex"] = warehouse["bank_opex"] + warehouse["excel_opex"]
warehouse["gross_profit"] = warehouse["revenue"] - warehouse["cogs"]
warehouse["net_income"] = warehouse["gross_profit"] - warehouse["opex"]
warehouse = warehouse[["revenue", "cogs", "gross_profit", "opex", "net_income"]].reset_index()
warehouse = warehouse.sort_values("period")

warehouse.to_csv("output/warehouse_monthly.csv", index=False)

print(f"Consolidated {len(warehouse)} months from 3 sources (ERP, Bank, Excel)")
print(f"-> output/warehouse_monthly.csv")
print()
print(warehouse.to_string(index=False, float_format="{:,.0f}".format))
