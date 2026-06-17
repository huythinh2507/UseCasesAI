"""
Inventory Intelligence — Use Case #3
1. ABC classification (by revenue contribution)
2. Aging analysis (slow-moving / dead stock)
3. EOQ + reorder point per SKU
4. Overstock / understock detection
5. Purchase recommendations
"""

import pandas as pd
import numpy as np

# ── Load data ─────────────────────────────────────────────────────────────────
sku_df      = pd.read_csv("data/sku_master.csv")
sales_df    = pd.read_csv("data/sales_history.csv", parse_dates=["date"])
snapshot    = pd.read_csv("data/inventory_snapshot.csv")

# ── 1. ABC Classification ─────────────────────────────────────────────────────
revenue = (
    sales_df.merge(sku_df[["sku_id", "unit_cost"]], on="sku_id")
    .assign(revenue=lambda x: x["demand"] * x["unit_cost"])
    .groupby("sku_id")["revenue"]
    .sum()
    .reset_index()
    .sort_values("revenue", ascending=False)
)
revenue["cumulative_pct"] = revenue["revenue"].cumsum() / revenue["revenue"].sum() * 100
revenue["abc_class"] = pd.cut(
    revenue["cumulative_pct"],
    bins=[0, 70, 90, 100],
    labels=["A", "B", "C"]
)

print("=== 1. ABC Classification ===")
print(revenue.groupby("abc_class").agg(
    sku_count=("sku_id", "count"),
    total_revenue=("revenue", "sum")
).assign(revenue_pct=lambda x: (x["total_revenue"] / x["total_revenue"].sum() * 100).round(1)))

# ── 2. Aging Analysis ─────────────────────────────────────────────────────────
def aging_bucket(days):
    if days <= 30:   return "Fresh (<30 days)"
    elif days <= 60: return "Normal (30-60 days)"
    elif days <= 90: return "Slow-moving (60-90 days)"
    else:            return "Dead stock (>90 days)"

snapshot["aging_bucket"] = snapshot["days_on_hand"].apply(aging_bucket)

print("\n=== 2. Aging Analysis ===")
aging_summary = snapshot.groupby("aging_bucket").agg(
    sku_count=("sku_id", "count"),
    total_stock_value=("stock_value", "sum")
).sort_values("total_stock_value", ascending=False)
print(aging_summary)

dead_stock = snapshot[snapshot["days_on_hand"] > 90][
    ["sku_id", "sku_name", "category", "closing_stock", "unit_cost", "stock_value", "days_on_hand"]
].sort_values("stock_value", ascending=False)
print(f"\nDead stock SKUs ({len(dead_stock)} items, total value: {dead_stock['stock_value'].sum():,.0f}):")
print(dead_stock.head(10).to_string(index=False))

# ── 3. EOQ + Reorder Point ────────────────────────────────────────────────────
avg_demand = sales_df.groupby("sku_id")["demand"].agg(["mean", "std"]).reset_index()
avg_demand.columns = ["sku_id", "avg_monthly_demand", "std_monthly_demand"]
avg_demand["avg_daily_demand"] = avg_demand["avg_monthly_demand"] / 30

eoq_df = avg_demand.merge(sku_df, on="sku_id")
eoq_df["annual_demand"] = eoq_df["avg_monthly_demand"] * 12
eoq_df["holding_cost"]  = eoq_df["unit_cost"] * eoq_df["holding_cost_pct"]

# EOQ = sqrt(2 * D * S / H)
eoq_df["eoq"] = np.sqrt(
    2 * eoq_df["annual_demand"] * eoq_df["ordering_cost"] / eoq_df["holding_cost"]
).round(0).astype(int)

# Reorder Point = demand during lead time + safety stock (1.65 * std * sqrt(lead_time/30))
eoq_df["lead_time_months"] = eoq_df["lead_time_days"] / 30
eoq_df["safety_stock"]     = (
    1.65 * eoq_df["std_monthly_demand"] * np.sqrt(eoq_df["lead_time_months"])
).round(0).astype(int)
eoq_df["reorder_point"]    = (
    eoq_df["avg_daily_demand"] * eoq_df["lead_time_days"] + eoq_df["safety_stock"]
).round(0).astype(int)

# Use max(EOQ, MOQ)
eoq_df["order_qty"] = np.maximum(eoq_df["eoq"], eoq_df["min_order_qty"])

print("\n=== 3. EOQ & Reorder Point (sample 5 SKUs) ===")
print(eoq_df[["sku_id", "avg_monthly_demand", "eoq", "min_order_qty",
              "order_qty", "safety_stock", "reorder_point", "lead_time_days"]]
      .head(5).to_string(index=False))

# ── 4. Overstock / Understock Detection ──────────────────────────────────────
merged = snapshot.merge(eoq_df[["sku_id", "reorder_point", "order_qty"]], on="sku_id")
merged["months_of_stock"] = (merged["closing_stock"] / merged["avg_monthly_demand"]).round(1)

OVERSTOCK_MONTHS  = 3
UNDERSTOCK_MONTHS = 0.5

merged["stock_status"] = "Normal"
merged.loc[merged["months_of_stock"] > OVERSTOCK_MONTHS,  "stock_status"] = "Overstock"
merged.loc[merged["months_of_stock"] < UNDERSTOCK_MONTHS, "stock_status"] = "Understock"
merged.loc[merged["closing_stock"] <= merged["reorder_point"], "stock_status"] = "Reorder Now"

print("\n=== 4. Stock Status Summary ===")
print(merged["stock_status"].value_counts())

# ── 5. Purchase Recommendations ───────────────────────────────────────────────
reorder = merged[merged["stock_status"] == "Reorder Now"][
    ["sku_id", "sku_name", "supplier", "closing_stock", "reorder_point",
     "order_qty", "unit_cost", "lead_time_days", "stock_status"]
].copy()
reorder["order_value"] = (reorder["order_qty"] * reorder["unit_cost"]).round(2)
reorder = reorder.sort_values("order_value", ascending=False)

print(f"\n=== 5. Purchase Recommendations ({len(reorder)} SKUs need reordering) ===")
print(reorder.head(10).to_string(index=False))
print(f"\nTotal recommended order value: {reorder['order_value'].sum():,.0f}")

# ── Save outputs ──────────────────────────────────────────────────────────────
merged.merge(revenue[["sku_id", "abc_class"]], on="sku_id").to_csv("output/inventory_analysis.csv", index=False)
reorder.to_csv("output/purchase_recommendations.csv", index=False)
dead_stock.to_csv("output/dead_stock.csv", index=False)

print("\nOutputs saved to output/")
