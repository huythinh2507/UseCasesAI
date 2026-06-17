# AI for F&A — Solution Architecture (C4 Model)

> **Status:** Design document for discussion (not yet implemented).
> **Source:** CFO's notes on priority use cases for applying AI to Finance & Accounting.
> **Model:** C4 (Context → Container → Component → Code). The Code level is omitted at this stage.

---

## 🎯 Solution Philosophy

All 5 of the CFO's use cases are essentially **one layered system**, not 5 separate apps:

```
        ┌─────────── Consumption layer (CFO, Finance team) ──────┐
        │   Dashboard · Alerts · Natural-language Q&A            │
        ├──────────────── AI / Intelligence layer ──────────────┤
        │  Forecast · Anomaly · Prediction · Auto-insight        │
        ├──────────────── Data layer (#4 - FOUNDATION) ─────────┤
        │     Data Warehouse = Single Source of Truth           │
        ├──────────────── Data Ingestion layer ─────────────────┤
        │   ERP/Accounting · Bank · Excel · CRM/Sales           │
        └────────────────────────────────────────────────────────┘
```

👉 **#4 (Data Foundation) is the bedrock.** The other 4 use cases are "AI modules" plugged on top of the same data warehouse.

---

## 📐 C4 — Level 1: System Context

*Who uses the system, and what external systems it connects to.*

```mermaid
graph TB
    CFO([👤 CFO])
    FIN([👤 Finance/Accounting])
    PROC([👤 Procurement])
    AR([👤 Collections officer])

    SYS[["🤖 AI F&A Platform<br/>(System to be built)"]]

    ERP[("🏢 Accounting/ERP software<br/>MISA, Fast, SAP")]
    BANK[("🏦 Bank<br/>statements / API")]
    XLS[("📄 Excel / Google Sheets")]
    CRM[("🛒 Sales / CRM")]
    MAIL[("✉️ Email / Zalo<br/>payment reminders")]

    CFO --> SYS
    FIN --> SYS
    PROC --> SYS
    AR --> SYS

    ERP --> SYS
    BANK --> SYS
    XLS --> SYS
    CRM --> SYS
    SYS --> MAIL
```

| Role | What they use it for |
|---|---|
| **CFO** | View master dashboard, cash forecast, P&L, alerts |
| **Finance/Accounting** | Operate the system, verify data, adjust forecasts |
| **Procurement** | Receive inventory / MOQ recommendations |
| **Collections officer** | Receive prioritized collection list, auto-reminders |

---

## 📦 C4 — Level 2: Container

*What deployable "running blocks" (apps, services, databases) the system consists of.*

```mermaid
graph TB
    subgraph EXT[External data sources]
        ERP[(ERP/Accounting)]
        BANK[(Bank)]
        XLS[(Excel/Sheets)]
        CRM[(Sales/CRM)]
    end

    subgraph PLATFORM[AI F&A Platform]
        ING["🔌 Ingestion / ETL<br/>(collect + clean)"]
        DWH[("🗄️ Data Warehouse<br/>Single Source of Truth")]
        DBT["⚙️ Transformation Job (dbt)<br/>(performs data modeling)"]
        AI["🧠 AI/ML Service<br/>(forecast, anomaly, predict)"]
        LLM["💬 AI Assistant / LLM<br/>(insight + NLP Q&A)"]
        API["⚙️ Backend API"]
        ALERT["🔔 Alert & Notification"]
        UI["📊 Dashboard (Web)"]
    end

    USERS([👥 CFO & Finance team])

    ERP --> ING
    BANK --> ING
    XLS --> ING
    CRM --> ING

    ING --> DWH
    DWH --> DBT
    DBT --> DWH
    DWH --> AI
    DWH --> API
    AI --> API
    AI --> ALERT
    API --> LLM
    LLM --> API
    API --> UI
    ALERT --> USERS
    UI --> USERS
```

**Explanation of each block:**

| Container | Responsibility | Suggested tech |
|---|---|---|
| **Ingestion/ETL** | Pull data from ERP/bank/Excel, clean it. **Refresh cadence:** bank statements daily, ERP transactions nightly, Excel/manual uploads on-demand | Python (Airbyte/Dagster) or n8n |
| **Data Warehouse** | Centralized data store = single source of truth (a **database**, OLAP-optimized) | PostgreSQL / BigQuery / DuckDB |
| **Transformation Job (dbt)** | Runs the **data modeling** (Raw → Staging → Mart). This is a running tool, not just an action | dbt / SQL |
| **AI/ML Service** | Forecasting, anomaly detection, bad-debt prediction | Python (Prophet, scikit-learn, XGBoost) |
| **AI Assistant (LLM)** | Auto-generate narrative insights on the dashboard (e.g. "Cash is projected to drop below threshold in 12 days due to AP cluster") + let CFO ask questions in natural language | Claude API |
| **Backend API** | Bridge between data ↔ interface | FastAPI |
| **Alert/Notification** | Push alerts for cash shortfalls, overdue debt | Email/Zalo/Slack |
| **Dashboard** | Interface for CFO & team | Streamlit (fast) or React + Power BI |

> ⚠️ Note: a C4 "Container" means **something that runs or stores state** (app, service, database) — **not** a Docker container. "Data modeling" itself is an **action**; the thing that appears as a container is the **tool that executes it (dbt)**.

---

## 🗄️ Inside the Data Warehouse — Layered Architecture

A proper Data Warehouse is not a single table layer; it is split into **layers** (a.k.a. medallion architecture).

```mermaid
flowchart TB
    SRC["Sources: ERP, Bank, Excel"] --> RAW

    subgraph DWH[Data Warehouse]
        RAW["🥉 RAW / Landing (Bronze)<br/>copied as-is, untouched"]
        STG["🥈 STAGING (Silver)<br/>cleaned, typed, deduplicated"]
        MART["🥇 MART / Modeled (Gold)<br/>Star Schema - fact + dimension"]

        RAW -->|clean| STG
        STG -->|model| MART
    end

    MART --> AI[AI Service]
    MART --> DASH[Dashboard]
```

| Layer | Common name | Contains | Characteristic |
|---|---|---|---|
| **1. Raw** | Landing / Bronze | Exact copy from source, nothing changed | Still dirty — kept as original for traceability |
| **2. Staging** | Cleaned / Silver | Cleaned: dedup, fixed types (dates, numbers), standardized names | Clean but not yet business-shaped |
| **3. Mart** | Modeled / Gold | **Star Schema** (fact + dimension), ready to use | Query-ready for AI & dashboard |

> 💡 OLTP databases (ERP) **normalize** (3NF) to write fast and avoid duplication. A Data Warehouse (OLAP) typically **denormalizes** into a **Star Schema** to read/aggregate fast. So "data modeling" here usually means denormalizing — the opposite of normalization.

---

## 🧩 C4 — Level 3: Component (mapped to the CFO's 5 use cases)

*Inside the "AI/ML Service" — this is where the 5 use cases live.*

```mermaid
graph LR
    DWH[("Data Warehouse")] --> ENGINE

    subgraph ENGINE[AI/ML Service]
        C1["💰 Cash Engine<br/>#1 Cash + forecast"]
        C2["📊 P&L Forecast<br/>#2 Rolling forecast"]
        C3["📦 Inventory Engine<br/>#3 Aging, MOQ, optimization"]
        C5["🧾 AR Engine<br/>#5 Bad debt, collection priority"]
        ANOM["⚠️ Anomaly Detector<br/>(shared)"]
    end

    C1 --> OUT[/"Insight + Alerts + Dashboard"/]
    C2 --> OUT
    C3 --> OUT
    C5 --> OUT
    ANOM --> OUT
```

| # | Component | Input (from DWH) | What AI does | Output for CFO |
|---|---|---|---|---|
| 1 | **Cash Engine** ⭐ | Inflows/outflows, bank balances, receivables | Forecast cash flow 30–90 days, alert on shortfall + outliers | Real-time cash position, forecast charts, alerts |
| 2 | **P&L Forecast** | Revenue, costs by period | Rolling revenue/cost forecast, best/worst scenarios | Dynamic P&L forecast, scenarios |
| 3 | **Inventory Engine** | Stock levels, sales history, lead time | Aging analysis, MOQ suggestions, over/understock alerts | Purchase recommendations, less locked capital |
| 5 | **AR Engine** | Invoices, customer payment history | Predict bad debt, risk scoring, collection prioritization | Prioritized collection list + auto-reminders |
| 4 | *(this is the DWH + Modeling + Dashboard from Level 2 — the foundation layer)* | | | |

---

## 🔬 C4 — Level 3 (detail): Cash Forecast flow (#1 — top priority)

*Zooming into the most important use case to see how data flows.*

```mermaid
flowchart TB
    subgraph SRC[Sources]
        S1[Bank statements]
        S2[Accounts Receivable - AR]
        S3[Accounts Payable - AP]
        S4[Planned inflows/outflows]
    end

    S1 --> DWH[("Data Warehouse")]
    S2 --> DWH
    S3 --> DWH
    S4 --> DWH

    DWH --> POS["📍 Compute cash position<br/>real-time"]
    DWH --> FC["🔮 Forecast model<br/>(time-series)"]

    FC --> SCEN["Scenarios<br/>best / base / worst"]
    POS --> ALERT{"⚠️ Threshold check"}
    SCEN --> ALERT

    ALERT -->|Cash shortfall ahead| WARN["🔔 Shortfall alert"]
    ALERT -->|Abnormal figures| OUT2["🔔 Outlier alert"]
    ALERT -->|Normal| DASH["📊 Dashboard"]

    WARN --> CFO([👤 CFO])
    OUT2 --> CFO
    DASH --> CFO
```

---

## 🔬 C4 — Level 3 (detail): P&L Rolling Forecast flow (#2)

*How continuous P&L planning works — from data to dynamic forecast.*

```mermaid
flowchart TB
    subgraph SRC[Sources]
        S1[Revenue data - invoices / CRM]
        S2[Cost data - AP / payroll / COGS]
        S3[Budget / plan data]
    end

    S1 --> DWH[("Data Warehouse")]
    S2 --> DWH
    S3 --> DWH

    DWH --> ACT["📍 Actual P&L<br/>(current period, updated nightly)"]
    DWH --> FC["🔮 Rolling Forecast model<br/>(revenue + cost, time-series)"]

    FC --> SCEN["Scenarios<br/>best / base / worst"]
    ACT --> VAR{"Variance check<br/>Actual vs Plan"}
    SCEN --> VAR

    VAR -->|Significant deviation| ALERT["🔔 Deviation alert to CFO"]
    VAR -->|Within tolerance| DASH["📊 P&L Dashboard<br/>+ AI narrative summary"]

    ALERT --> CFO([👤 CFO])
    DASH --> CFO
```

**Key behaviours:**

- Forecast updates **nightly** as new transactions land in the DWH — it is always a rolling view, never a static snapshot.
- Scenario engine runs **best / base / worst** by adjusting revenue growth rate and cost assumptions.
- LLM auto-generates a short narrative on the dashboard (e.g. *"Gross margin is trending 2 pts below plan driven by raw material costs — worst-case now shows breakeven in Q3"*).

---

## 🗺️ Implementation Roadmap (proposed)

| Phase | What to do | Why |
|---|---|---|
| **Phase 0** | Survey the real data sources (which ERP? can it export?) | Without data, nothing can be built |
| **Phase 1** | **#4 Data Foundation** — Ingestion + DWH + a basic dashboard | Mandatory bedrock, also a quick win for the CFO |
| **Phase 2** | **#1 Cash visibility & forecast** | CFO's #1 priority, clearest value |
| **Phase 3** | **#5 AR** then **#3 Inventory** | Direct impact on working capital |
| **Phase 4** | **#2 P&L rolling forecast** + AI Assistant Q&A | Advanced, needs stable data first |

```mermaid
flowchart LR
    P0[Phase 0<br/>Data survey] --> P1[Phase 1<br/>Data Foundation #4]
    P1 --> P2[Phase 2<br/>Cash Forecast #1]
    P2 --> P3[Phase 3<br/>AR #5 + Inventory #3]
    P3 --> P4[Phase 4<br/>P&L #2 + AI Assistant]
```

---

## 🔁 Data quality changes the *phasing*, not the *architecture*

Defining the data-availability risk does **not** redesign the solution — but it changes 3 things:

| Source data situation | How the Ingestion layer changes | Impact |
|---|---|---|
| **A — ERP has API, clean data** ✅ | Thin ingestion, connect directly, little cleaning | Move fast, AI runs early, low risk |
| **B — Data in Excel/manual, no API** ⚠️ | Add upload portal, **thick validation + cleaning layer**, standardization rules | Slower Phase 1, AI still feasible |
| **C — Data missing / insufficient history** 🛑 | Must **build data collection first**, or reduce scope | Some AI (esp. forecast) **must be deferred** |

- **Cash (#1)** and **P&L (#2)** forecasts need **12–24 months of clean history** → cannot start early if source data lacks it.
- **Inventory (#3)** and **AR (#5)** need **correct current data** more than long history → can start earlier even with poor history.

> So if data is verified, **re-order the phases by data availability** rather than rigidly doing "Cash first."

---

## ⚠️ Risks & decisions to make early

1. **Data quality & accessibility** — the biggest risk, not the AI part. Can the ERP export/provide an API?
2. **AI forecasting needs history** — good forecasts need at least 12–24 months of clean data.
3. **Build vs buy** — some parts (BI dashboard) could use Power BI instead of custom code.
4. **Entities / departments / multi-currency** — affects how the data model is designed from day one.

---

## ✅ Requirement coverage check (CFO use cases → solution)

| Use case | Business value the CFO wants | Covered? | Where in C4 |
|---|---|---|---|
| #1 Cash | Liquidity control, faster decisions | ✅ | Cash Engine + Anomaly + Alert |
| #2 P&L | Static → Dynamic planning | ✅ | P&L Engine |
| #3 Inventory | Less locked capital, higher turnover | ✅ | Inventory Engine |
| #4 Data | Single source of truth, less manual reporting | ✅ | DWH + dbt + Dashboard + LLM |
| #5 AR | Better collection, lower DSO | ✅ | AR Engine + Email/Zalo |

**→ All 5/5 of the CFO's use cases have a place in the C4 architecture. No requirement is missed.**

---

## 📎 Possible next steps

- 🔍 Drill into another use case (P&L / Inventory / AR) with a flow diagram like Cash.
- 🛠️ Finalize the concrete tech stack + effort estimate (man-months) per phase.
- 📄 Turn this into slides / Word to present to the CFO.
- 📋 Build the **Phase 0 data-survey checklist** to take to IT/Accounting.

---

*This is a discussion document and will be updated after surveying the actual data sources.*
