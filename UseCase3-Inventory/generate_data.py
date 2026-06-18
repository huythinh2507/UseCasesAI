"""
Generate synthetic inventory data for 50 SKUs over 24 months.
Simulates: stock levels, sales history, lead times, unit costs, reorder points.
"""

import pandas as pd
import numpy as np

SEED = 42
np.random.seed(SEED)

N_SKUS   = 50
N_MONTHS = 24
START_DATE = "2024-01-01"

categories = ["Raw Material", "Packaging", "Finished Goods", "Spare Parts", "Consumables"]
suppliers  = ["Supplier A", "Supplier B", "Supplier C", "Supplier D"]

skus = []
for i in range(1, N_SKUS + 1):
    category  = np.random.choice(categories)
    unit_cost = round(np.random.uniform(5, 500), 2)
    skus.append({
        "sku_id":        f"SKU-{i:03d}",
        "sku_name":      f"Product {i:03d}",
        "category":      category,
        "unit_cost":     unit_cost,
        "lead_time_days": int(np.random.choice([7, 14, 21, 30, 45, 60])),
        "supplier":      np.random.choice(suppliers),
        "min_order_qty": int(np.random.choice([10, 20, 50, 100, 200, 500])),
        "holding_cost_pct": round(np.random.uniform(0.15, 0.30), 2),
        "ordering_cost":    round(np.random.uniform(50, 300), 2),
    })

sku_df = pd.DataFrame(skus)

# Monthly sales history per SKU
dates = pd.date_range(START_DATE, periods=N_MONTHS, freq="ME")
records = []

for _, sku in sku_df.iterrows():
    base_demand = np.random.uniform(20, 500)
    trend       = np.linspace(0, base_demand * 0.2, N_MONTHS)
    seasonality = base_demand * 0.3 * np.sin(2 * np.pi * (dates.month - 3) / 12)
    noise       = np.random.normal(0, base_demand * 0.1, N_MONTHS)
    demand      = np.maximum(0, base_demand + trend + seasonality + noise).round(0).astype(int)

    # Simulate stock: start with 3 months of stock, replenish when low
    stock = int(base_demand * 3)
    for idx, (date, d) in enumerate(zip(dates, demand)):
        stock_before = stock
        stock = max(0, stock - d)
        # Simple replenishment: reorder when stock < 1 month demand
        if stock < base_demand:
            stock += int(base_demand * 2)

        records.append({
            "date":          date,
            "sku_id":        sku["sku_id"],
            "opening_stock": stock_before,
            "demand":        d,
            "closing_stock": stock,
            "stockout":      1 if stock_before < d else 0,
        })

sales_df = pd.DataFrame(records)

# Compute last-month stock snapshot for aging analysis
latest = sales_df[sales_df["date"] == sales_df["date"].max()].copy()
snapshot = latest.merge(sku_df, on="sku_id")

# Days of stock on hand
avg_monthly_demand = sales_df.groupby("sku_id")["demand"].mean().reset_index()
avg_monthly_demand.columns = ["sku_id", "avg_monthly_demand"]
snapshot = snapshot.merge(avg_monthly_demand, on="sku_id")
snapshot["days_on_hand"] = (
    snapshot["closing_stock"] / (snapshot["avg_monthly_demand"] / 30)
).round(1)
snapshot["stock_value"] = (snapshot["closing_stock"] * snapshot["unit_cost"]).round(2)

# Supplier reliability scorecard (on-time delivery % and fill rate %)
# Better suppliers = lower safety stock needed
supplier_reliability = pd.DataFrame([
    {"supplier": "Supplier A", "on_time_pct": 0.96, "fill_rate_pct": 0.98, "quality_reject_pct": 0.01},
    {"supplier": "Supplier B", "on_time_pct": 0.81, "fill_rate_pct": 0.88, "quality_reject_pct": 0.04},
    {"supplier": "Supplier C", "on_time_pct": 0.72, "fill_rate_pct": 0.79, "quality_reject_pct": 0.08},
    {"supplier": "Supplier D", "on_time_pct": 0.90, "fill_rate_pct": 0.93, "quality_reject_pct": 0.02},
])
supplier_reliability["reliability_score"] = (
    supplier_reliability["on_time_pct"] * supplier_reliability["fill_rate_pct"]
).round(3)
# Safety stock multiplier: perfect supplier (1.0) = 1.0x, worst supplier = up to 1.5x
supplier_reliability["safety_stock_multiplier"] = (
    2.0 - supplier_reliability["reliability_score"]
).round(3)

sku_df.to_csv("data/sku_master.csv", index=False)
sales_df.to_csv("data/sales_history.csv", index=False)
snapshot.to_csv("data/inventory_snapshot.csv", index=False)
supplier_reliability.to_csv("data/supplier_reliability.csv", index=False)

print(f"Generated {N_SKUS} SKUs x {N_MONTHS} months = {len(sales_df)} records.")
print(f"\nSample snapshot (top 5 by stock value):")
print(snapshot[["sku_id","category","closing_stock","unit_cost","stock_value","days_on_hand"]]
      .sort_values("stock_value", ascending=False).head())
