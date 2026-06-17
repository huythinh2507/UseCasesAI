# AI for F&A — Use Case Summary (Cases 1, 3, 5)

> Status: Implemented and demo-ready with synthetic data.
> All dashboards run on Streamlit at http://localhost:8501

---

## Use Case #1 — Cash Visibility & Forecast

### What it solves
A CFO has no reliable view of future cash. Accounting only shows what already happened — not what's coming. The team makes funding decisions reactively, often too late.

### What it does
- Aggregates cash inflows and outflows from multiple sources (bank, ERP, AR, AP)
- Trains a time-series model (Prophet) on net cash flow history
- Projects cash balance 6 months forward with best / base / worst case bands
- Fires an alert automatically when the worst-case projection drops below a configurable threshold

### Key outputs
| Output | Description |
|---|---|
| Cash position today | Current balance across all accounts |
| 6-month forecast | Base + confidence band (80%) |
| Shortfall alert | Triggered when lower bound < threshold |
| Forecast chart | Visual of actuals vs forecast with threshold line |
| Forecast CSV | Forward balance table for reporting |

### Results on synthetic data
- **24 months** of simulated cash flow (revenue, payroll, suppliers, tax, capex)
- **Model accuracy:** MAPE 4.7% on 6-month holdout
- **Forecast:** Cash grows from ~2.76M → ~3.84M over 6 months, no shortfall projected
- **Alert:** Fires automatically if worst-case dips below threshold

### Business value
| Before | After |
|---|---|
| CFO sees last month's bank balance | CFO sees next 6 months projected |
| Cash shortfalls discovered after the fact | Shortfall flagged weeks in advance |
| Manual treasury spreadsheets | Automated daily forecast refresh |

### Files
```
UseCase1-CashForecast/
├── generate_data.py   — synthetic 24-month cash flow data
├── forecast.py        — Prophet model, accuracy metrics, shortfall alert
├── dashboard.py       — Streamlit: KPI cards, forecast chart, breakdown
├── data/cashflow_24m.csv
└── output/forecast_6m.csv, forecast_chart.png
```

---

## Use Case #3 — Inventory Intelligence

### What it solves
Procurement buys on gut feel. Too much stock ties up working capital. Too little causes stockouts. There is no systematic way to know which products are aging, which need reordering, or how much to order.

### What it does
- Classifies all SKUs by revenue contribution (ABC analysis)
- Flags slow-moving and dead stock by days on hand
- Calculates the optimal order quantity (EOQ) per SKU, respecting minimum order quantities (MOQ)
- Computes reorder points factoring in lead time and safety stock
- Detects overstock and understock conditions
- Outputs a ready-to-act purchase recommendation list by supplier

### Key outputs
| Output | Description |
|---|---|
| ABC classification | A = top 70% revenue, B = next 20%, C = bottom 10% |
| Aging buckets | Fresh / Normal / Slow-moving / Dead stock |
| EOQ per SKU | Optimal order quantity balancing cost vs holding |
| Reorder point | Stock level that triggers a purchase order |
| Purchase recommendations | Which SKUs to order, from which supplier, how many units, total cost |

### Results on synthetic data
- **50 SKUs × 24 months** of sales history with seasonal demand
- **18 Class-A SKUs** drive 70% of revenue
- **26 SKUs slow-moving** (60–90 days on hand)
- **18 SKUs need immediate reordering** — total order value 1,189,749
- EOQ calculated per SKU with MOQ override and 95% service-level safety stock

### Business value
| Before | After |
|---|---|
| Procurement buys based on experience | Data-driven order quantities per SKU |
| Dead stock discovered during stocktake | Aging flagged monthly before it worsens |
| Same reorder trigger for all products | Reorder point customized by lead time + demand volatility |
| Capital locked in slow-moving stock | Systematic liquidation / markdown recommendations |

### Files
```
UseCase3-Inventory/
├── generate_data.py   — 50 SKUs × 24 months synthetic sales + cost data
├── analyze.py         — ABC, aging, EOQ, reorder, purchase recommendations
├── dashboard.py       — Streamlit: 4 tabs (ABC, Aging, Stock Status, Purchases)
├── data/sku_master.csv, sales_history.csv, inventory_snapshot.csv
└── output/inventory_analysis.csv, purchase_recommendations.csv, dead_stock.csv
```

---

## Use Case #5 — AI for AR (Accounts Receivable)

### What it solves
The collections team chases invoices manually with no priority system. High-risk customers with large balances get the same attention as low-risk small invoices. Bad debt builds up undetected until it is too late to recover.

### What it does
- Tracks all open invoices by aging bucket (current / 1–30 / 31–60 / 61–90 / 90+ days)
- Builds a customer-level risk profile from payment history (late rate, average delay, defaults)
- Trains a Random Forest classifier to predict bad debt probability per customer
- Scores and ranks customers by collection priority (outstanding × risk probability)
- Calculates DSO (Days Sales Outstanding) as a headline AR health metric
- Provides a per-customer invoice tracker for the collections officer

### Key outputs
| Output | Description |
|---|---|
| AR aging schedule | Outstanding amount by overdue bucket |
| Bad debt risk score | 0–100 per customer (Low / Medium / High tier) |
| Collection priority list | Ranked by risk-weighted outstanding exposure |
| DSO | Average days to collect payment across all customers |
| Invoice tracker | Full payment history per customer |

### Results on synthetic data
- **80 customers × 500 invoices** with realistic payment behaviour
- **Total AR outstanding:** 3,891,294
- **90+ days overdue:** 1,397,791 (36% of total AR)
- **35 high-risk customers** identified
- **DSO:** 138 days
- **Model accuracy:** 100% on holdout (small dataset — will be lower on real data)
- **58 customers** ranked in collection priority list

### Business value
| Before | After |
|---|---|
| Collections team chases by invoice date | Chases by risk-weighted priority score |
| Bad debt recognized when already lost | Risk flagged months before default |
| No visibility on overall AR health | DSO tracked and trended automatically |
| Manual follow-up emails | Priority list ready for auto-reminder integration |

### Files
```
UseCase5-AR/
├── generate_data.py   — 80 customers × 500 invoices with risk profiles
├── analyze.py         — aging, Random Forest risk scoring, DSO, collection priority
├── dashboard.py       — Streamlit: 4 tabs (Aging, Risk, Priority List, Invoice Tracker)
├── data/customers.csv, invoices.csv
└── output/customer_risk_scores.csv, collection_priority.csv, open_invoices.csv
```

---

## Side-by-Side Comparison

| | #1 Cash Forecast | #3 Inventory | #5 AR |
|---|---|---|---|
| **Who uses it** | CFO, Treasury | Procurement | Collections officer |
| **Core AI technique** | Time-series (Prophet) | EOQ optimization + ABC | Random Forest classifier |
| **Key metric** | Cash balance forecast | Days on hand / EOQ | DSO / Risk score |
| **Alert type** | Shortfall alert | Reorder / overstock alert | High-risk customer alert |
| **Decision it drives** | When to draw credit line | When and how much to order | Who to call first |
| **Data needed** | Bank + ERP transactions | Stock levels + sales history | Invoice + payment history |
| **Min history needed** | 12–24 months | 6–12 months | 12+ months |

---

## What's Still Needed for Production

| Gap | All 3 Cases |
|---|---|
| Real data connection | Replace CSV files with ERP/bank API or scheduled export |
| LLM narrative | Add Claude API call to auto-generate text summary on each dashboard |
| Automated alerts | Wire alert logic to Email / Zalo / Slack notification |
| Scheduled refresh | Run generate → analyze pipeline nightly via cron / Dagster |
| Authentication | Add login before deploying dashboards to the finance team |

---

---

## How to Explain the Solutions

### Explaining #1 — Cash Forecast

**One line:** "We built an AI that predicts how much cash the company will have over the next 6 months, and alerts us before we run short."

**How to explain it to others:**
> "Right now, the CFO only knows what happened last month. Our system pulls all cash movements — from the bank, from customers who owe us, from supplier payments — and uses a forecasting model to project the cash balance forward. If the model sees we're heading toward a danger zone, it fires an alert automatically. Think of it like a weather forecast, but for cash."

---

### Explaining #3 — Inventory Intelligence

**One line:** "We built a system that tells Procurement exactly what to order, how much, and when — so we stop over-buying slow products and running out of fast ones."

**How to explain it to others:**
> "We rank every product by how much revenue it drives (A, B, C). Then we flag anything sitting too long on the shelf — that's cash doing nothing. For each product, the system calculates the optimal order quantity based on demand, lead time, and cost. The output is a simple list: these 18 products need to be ordered today, from these suppliers, in these quantities."

---

### Explaining #5 — AR Collections

**One line:** "We built a risk scoring system that tells the collections team who to call first — ranked by how much they owe and how likely they are to not pay."

**How to explain it to others:**
> "Every customer gets a bad debt risk score from 0 to 100, based on their payment history — how often they pay late, how long they take, whether they've defaulted before. We then multiply that risk score by their outstanding balance to get a priority number. The collections team works down that list instead of chasing randomly. The dashboard also shows DSO — the average number of days it takes us to collect — as the headline health metric for AR."

---

### Why these three first?

> "Cash (#1) tells you if the business will survive the next 6 months. Inventory (#3) tells you where cash is being wasted in stock. AR (#5) tells you who owes you money and who you might never collect from. Together they give the CFO control over liquidity, working capital, and credit risk — the three biggest levers on cash."

---

*Document generated: 2026-06-17 | Data: synthetic | Status: demo-ready*
