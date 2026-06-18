# Lessons From Commercial Platforms — F&A Agentic AI
> What top commercial products do that our demos don't — and what to build next.

---

## Platform Reference Links

| Platform | Website | Category |
|---|---|---|
| [Kyriba](https://www.kyriba.com) | kyriba.com | Treasury |
| [Trovata](https://trovata.io) | trovata.io | Treasury / Cash Forecasting |
| [Float](https://floatapp.com) | floatapp.com | SMB Cash Forecasting |
| [Anaplan](https://www.anaplan.com) | anaplan.com | FP&A / Planning |
| [Workday Adaptive Planning](https://www.workday.com/en-us/products/adaptive-planning/overview.html) | workday.com/adaptive-planning | FP&A / Planning |
| [Pigment](https://www.pigment.com) | pigment.com | FP&A / Planning |
| [Coupa](https://www.coupa.com) | coupa.com | Spend / Inventory |
| [Blue Yonder](https://blueyonder.com) | blueyonder.com | Supply Chain / Inventory |
| [Netstock](https://www.netstock.com) | netstock.com | Inventory Intelligence |
| [OneStream](https://onestreamsoftware.com) | onestreamsoftware.com | CPM / Budget Variance |
| [Planful](https://planful.com) | planful.com | FP&A / Budget Variance |
| [Vena Solutions](https://venasolutions.com) | venasolutions.com | Excel-native FP&A |
| [HighRadius](https://www.highradius.com) | highradius.com | AR Collections / Treasury |
| [Billtrust](https://www.billtrust.com) | billtrust.com | AR Collections |
| [Tesorio](https://www.tesorio.com) | tesorio.com | AR + Cash Flow |

---

## Table of Contents
1. [Use Case 1 — Cash Flow Forecasting](#uc1)
2. [Use Case 2 — P&L Rolling Forecast](#uc2)
3. [Use Case 3 — Inventory Intelligence](#uc3)
4. [Use Case 4 — Budget vs Actual Variance](#uc4)
5. [Use Case 5 — AR Collections Risk Scoring](#uc5)
6. [Cross-Cutting Lessons](#cross)
7. [Priority Build List](#priority)

---

<a name="uc1"></a>
## Use Case 1 — Cash Flow Forecasting
**Commercial leaders:** Kyriba, Trovata, Float

### What they do that we don't

| Gap | What they do | What we can learn |
|---|---|---|
| **Real bank data** | Connect directly to bank APIs (Plaid, Swift, direct bank feeds) — no manual CSV | Our demo uses synthetic data; real value comes from live bank transactions |
| **13-week rolling window** | Standard treasury practice — week-by-week for next 13 weeks, not just 30 days | Add weekly granularity + rolling re-forecast every Monday |
| **Cash positioning** | Show cash across ALL accounts (multi-bank, multi-currency) in one view | Our demo assumes one account; real CFO needs consolidated view |
| **FX handling** | Automatic currency conversion, FX exposure alerts | Add currency dimension to forecast model |
| **Variance tracking** | Compare last week's forecast vs what actually happened — track forecast accuracy over time | Add forecast vs actual comparison after each period closes |
| **Treasury workflows** | Approve/reject cash movements, delegate authority levels | Add approval workflow layer on top of forecast alerts |

### Key lesson
> Trovata's biggest insight: **don't ask users to upload CSV files**. Connect to bank APIs directly and auto-categorize transactions using ML clustering. The forecast is only as good as the data pipeline feeding it.

### What to add to our demo
- [ ] Bank transaction categorization (cluster transactions into: payroll, vendor payments, customer receipts, tax, etc.)
- [x] 13-week rolling forecast view — added `weekly_summary` to `forecast_cash_flow()` response, aggregates daily → weekly buckets
- [ ] Forecast accuracy tracker — log each forecast, compare to actuals after 7/14/30 days
- [x] Feature importance — RF `feature_importances_` exposed via `get_feature_importance()` and `/api/v1/dashboard/feature-importance`
- [x] Plain-English narrative — rule-based `_generate_narrative()` added to every forecast response (no LLM key needed)

---

<a name="uc2"></a>
## Use Case 2 — P&L Rolling Forecast
**Commercial leaders:** Anaplan, Workday Adaptive Planning, Pigment

### What they do that we don't

| Gap | What they do | What we can learn |
|---|---|---|
| **Driver-based forecasting** | Forecast revenue by business driver: units sold × price, headcount × cost per head — not just extrapolating the P&L line | Pure time-series misses causality; drivers give CFO levers to pull |
| **Department ownership** | Each department head owns their forecast lines, submits via their own view | Forecasting is a collaborative process — one model isn't enough |
| **Version control** | Keep Budget v1, Forecast v2, Actuals side by side — compare any two versions | Need snapshot/versioning of each forecast run |
| **Top-down + bottom-up** | CFO sets top-down targets; business units submit bottom-up; system shows the gap | Two-way planning, not just one model output |
| **Rolling 12 months** | Always showing next 12 months, slides forward each month | Static horizon misses the rolling nature of real FP&A |
| **Narrative AI** | OneStream/Pigment generate written commentary: "Revenue missed by $2M due to delayed deal in APAC" | LLM layer on top of variance numbers explains the why |

### Key lesson
> Anaplan's core insight: **a forecast is a conversation between departments, not a single model output**. The AI helps aggregate and reconcile, but humans own the assumptions.

### What to add to our demo
- [ ] Driver table: let user define revenue = units × price, cost = headcount × rate
- [ ] LLM narrative layer: when variance > threshold, generate plain-English explanation
- [ ] Version compare: "Forecast May vs Forecast April — what changed and why"

---

<a name="uc3"></a>
## Use Case 3 — Inventory Intelligence
**Commercial leaders:** Coupa, Blue Yonder, Netstock

### What they do that we don't

| Gap | What they do | What we can learn |
|---|---|---|
| **Demand sensing** | Use POS data, weather, social signals, economic indicators to sense demand changes before they hit sales history | Our EOQ uses historical average — doesn't react to forward signals |
| **Supplier lead time variability** | Track actual vs promised lead time per supplier, factor into safety stock dynamically | We use fixed lead time; real suppliers are unreliable |
| **Multi-echelon** | Optimize stock across warehouse → distribution center → store simultaneously | Our model is single-location |
| **Substitution logic** | If SKU A is out, recommend SKU B substitution to avoid lost sale | Binary in-stock/out-of-stock misses revenue recovery options |
| **Markdown optimization** | ML model decides when and how much to discount aging inventory to maximize recovery | Our aging analysis flags dead stock but doesn't recommend the markdown price |
| **Supplier scorecard** | Rank suppliers by on-time delivery, quality, fill rate — feed into safety stock formula | Better suppliers = lower safety stock needed |

### Key lesson
> Blue Yonder's core insight: **safety stock is not a static formula** — it should decrease when a supplier is reliable and increase when they're not. Dynamic safety stock is the single biggest inventory optimization lever.

### What to add to our demo
- [x] Supplier reliability score — `supplier_reliability.csv` generated, `safety_stock_multiplier` applied per supplier in `analyze.py`; new Supplier Scorecard tab in dashboard
- [x] Markdown recommendation — dead stock table now shows `markdown_pct`, `markdown_price`, `recovery_value`, `carrying_cost_30d`
- [x] Forward-looking demand — seasonal index computed per SKU, adjusts EOQ demand input; shown in analysis output

---

<a name="uc4"></a>
## Use Case 4 — Budget vs Actual Variance
**Commercial leaders:** OneStream, Planful, Vena

### What they do that we don't

| Gap | What they do | What we can learn |
|---|---|---|
| **Automated root cause** | When variance > threshold, system drills down automatically: which cost center, which GL line, which transaction caused it | Our demo flags variance but doesn't drill to root cause |
| **Materiality filtering** | Only show variances above a materiality threshold — CFO doesn't need to see $500 overages | Alert fatigue kills adoption; filter noise |
| **Reforecast trigger** | When actual deviates from budget by X%, automatically trigger a reforecast for the rest of year | Variance analysis should feed back into forecasting loop |
| **Commentary workflow** | Finance BP writes explanation for each significant variance, links to supporting docs | Variance without explanation is useless for board reporting |
| **Chart of accounts mapping** | Handle different GL structures across business units by mapping to standard hierarchy | Real companies have messy COA; normalization is 80% of the work |
| **Continuous accounting** | Close faster by running variance checks daily, not just at month-end | Month-end close is too late; catch variances in-period |

### Key lesson
> OneStream's core insight: **variance analysis is only valuable if it closes the loop** — flag a variance → explain it → decide to reforecast or absorb → update the plan. Without the loop, it's just a report nobody acts on.

### What to add to our demo

- [ ] Materiality filter: user sets threshold (e.g. >5% AND >$50K) — only show those
- [ ] Drill-down: click on a variance line → see which transactions drove it
- [ ] Reforecast flag: mark variance as "absorbed" or "triggers reforecast" — feed back to UC2

---

<a name="uc5"></a>
## Use Case 5 — AR Collections Risk Scoring
**Commercial leaders:** HighRadius, Billtrust, Tesorio

### What they do that we don't

| Gap | What they do | What we can learn |
|---|---|---|
| **Payment network data** | Billtrust has data on how a customer pays OTHER vendors — not just you | Our model only uses your own invoice history; network data is far more predictive |
| **Promise-to-pay tracking** | Log when a customer promises to pay by a date, track if they follow through, feed into ML model | Behavioral data (do they keep promises?) is the best predictor of future payment |
| **Communication automation** | Auto-send reminder emails, escalate to phone call, then attorney letter based on risk score | Our demo scores risk but doesn't automate the action |
| **Dispute management** | Track disputed invoices separately — dispute ≠ delinquent, don't penalize in scoring | Mixing disputes with true bad debt inflates risk scores |
| **Collector workqueue** | Prioritize collector's daily work list by expected recovery value, not just days overdue | Score × outstanding amount = expected recovery — sort by that |
| **GPT dispute resolution** | HighRadius uses GPT to read dispute emails, categorize dispute type, suggest resolution | NLP layer on incoming customer communications |

### Key lesson
> HighRadius's core insight: **the score is not the product — the workflow is**. A risk score sitting in a dashboard does nothing. The value is in automatically routing high-risk accounts to the right collector with the right script at the right time.

### What to add to our demo

- [x] Promise-to-pay log — `promise_to_pay.csv` generated, `p2p_keep_rate` added as ML feature (ranked 3rd at 8.9% importance); new Promise to Pay tab in dashboard
- [x] Collector workqueue — `suggested_action` column added per customer based on days overdue + risk tier
- [x] Auto-email draft — rule-based `email_draft` generated per customer, selectable in dashboard Collection Priority tab

---

<a name="cross"></a>
## Cross-Cutting Lessons (all use cases)

### 1. Data connectivity is the real moat
Every commercial product's #1 differentiator is not the AI model — it's **direct integration with ERP, banks, and accounting software**. Workday, SAP, Oracle, QuickBooks, Xero. The ML is commodity; the integrations are the moat.

> **For our demos:** The biggest upgrade is replacing CSV uploads with live API connectors to QuickBooks or Xero for SMB, or SAP/Oracle for enterprise.

### 2. Explainability over accuracy
Commercial CFO tools prioritize **why** over **how accurate**. CFOs don't trust black-box models. Every prediction needs a plain-English explanation.

> **For our demos:** Add SHAP feature importance to every ML model — "This invoice is high risk because: DSO 45 days (+32%), credit utilization 89% (+28%), 3 prior disputes (+18%)."

### 3. Workflow > dashboard
A dashboard that shows a problem is worth little. A system that **routes the problem to the right person with the right action** is worth millions.

> **For our demos:** Add action layer — every alert should have a suggested next action and one-click to assign it.

### 4. Scenario planning is table stakes
Every commercial product at every price point has scenario analysis. Base / Optimistic / Stress is the minimum. Commercial tools add **custom scenario builder** where user defines their own assumptions.

> **For our demos:** Already have 4 scenarios in CFFA. Extend to let user modify assumptions (e.g. "what if DSO increases by 5 days?").

### 5. Audit trail and compliance
Every number in a finance system needs to be traceable — who ran it, when, with what data, what assumptions. Commercial tools log everything.

> **For our demos:** Add run log: timestamp, data snapshot, model version, who triggered forecast.

---

<a name="priority"></a>
## Priority Build List

Ranked by **impact vs effort**:

| Priority | Feature | Use Case | Effort | Impact | Status |
| --- | --- | --- | --- | --- | --- |
| 1 | LLM narrative on variance | UC4 | Low | High — CFO reads explanation, not numbers | [ ] |
| 2 | SHAP explainability on all ML models | UC1, UC5 | Low | High — trust and adoption | [x] Done (RF feature importance) |
| 3 | Collector workqueue (score × amount) | UC5 | Low | High — direct revenue recovery | [x] Done |
| 4 | 13-week rolling forecast view | UC1 | Medium | High — treasury standard | [x] Done (weekly summary) |
| 5 | Driver-based P&L inputs | UC2 | Medium | High — makes forecast actionable | [ ] |
| 6 | Supplier reliability score → safety stock | UC3 | Medium | Medium — better reorder logic | [x] Done |
| 7 | Promise-to-pay tracker | UC5 | Medium | Medium — improves model over time | [x] Done |
| 8 | Forecast accuracy tracker (forecast vs actual) | UC1 | Medium | Medium — builds trust over time | [ ] |
| 9 | Materiality filter on variance alerts | UC4 | Low | Medium — reduces noise | [ ] |
| 10 | Bank API connectivity (replace CSV) | UC1 | High | Very High — production-ready | [ ] |

---

*Document generated: 2026-06-18*
*Based on analysis of: Kyriba, Trovata, Float, Anaplan, Workday Adaptive, Pigment, Coupa, Blue Yonder, Netstock, OneStream, Planful, Vena, HighRadius, Billtrust, Tesorio*
