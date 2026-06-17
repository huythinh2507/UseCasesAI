# Open Source Repos — AI for F&A (by Use Case)

> Reference document for test-running open source code mapped to each of the CFO's 5 priority use cases.
> Repos are ordered by recommended priority within each use case.

---

## #1 Cash Visibility & Forecast

### 1. [Abrar2652/Cash-Flow-Forecast-Challenge-Solution-2020-TopCoder](https://github.com/Abrar2652/Cash-Flow-Forecast-Challenge-Solution-2020-TopCoder)
- **What it does:** End-to-end ML cash flow forecasting solution from a TopCoder hackathon. Covers data exploration, feature engineering, and model training using SciPy-based ML models.
- **Why run this:** Self-contained Jupyter notebook — easiest to run first. Step-by-step walkthrough from raw data to forecast output.
- **Stack:** Python, SciPy, Jupyter
- **Run it:**
  ```bash
  git clone https://github.com/Abrar2652/Cash-Flow-Forecast-Challenge-Solution-2020-TopCoder
  cd Cash-Flow-Forecast-Challenge-Solution-2020-TopCoder
  jupyter notebook
  ```

### 2. [rezacsedu/cash_liquidity_forecasting](https://github.com/rezacsedu/cash_liquidity_forecasting)
- **What it does:** Cash and liquidity forecasting using Python and PySpark. Explores multiple time-series approaches at scale.
- **Why run this:** Closest to the architecture's Cash Engine — handles multi-source data and liquidity horizon forecasting.
- **Stack:** Python, PySpark
- **Run it:**
  ```bash
  git clone https://github.com/rezacsedu/cash_liquidity_forecasting
  pip install -r requirements.txt
  jupyter notebook
  ```

### 3. [RakeshArya5/cash-flow-forecasting](https://github.com/RakeshArya5/cash-flow-forecasting)
- **What it does:** Monthly cash flow forecasting pipeline using ARIMA, forecasting 6 months out.
- **Why run this:** Lightweight ARIMA baseline — good for validating forecast logic before adding more complex models.
- **Stack:** Python, statsmodels
- **Run it:**
  ```bash
  git clone https://github.com/RakeshArya5/cash-flow-forecasting
  pip install -r requirements.txt
  python main.py
  ```

---

## #2 P&L Rolling Forecast

### 1. [gmineo/Financial-Forecasting-in-Python](https://github.com/gmineo/Financial-Forecasting-in-Python)
- **What it does:** Financial forecasting fundamentals using real-world datasets (Netflix, Tesla, Ford). Covers revenue and cost trend analysis using pandas.
- **Why run this:** Best starting point for P&L forecasting — clean notebooks, real data, easy to swap in your own P&L figures.
- **Stack:** Python, pandas, Jupyter
- **Gap to fill:** Scenario simulation (best/worst case) needs to be added on top.
- **Run it:**
  ```bash
  git clone https://github.com/gmineo/Financial-Forecasting-in-Python
  pip install pandas matplotlib
  jupyter notebook
  ```

### 2. [firmai/financial-machine-learning](https://github.com/firmai/financial-machine-learning)
- **What it does:** Curated collection of ML notebooks for financial forecasting — includes long-term revenue forecasting, factor models, and scenario analysis references.
- **Why run this:** Good for exploring ML approaches to P&L (XGBoost, regression) before committing to a model.
- **Stack:** Python, Jupyter, various ML libraries
- **Run it:** Browse notebooks at the repo root — pick relevant ones and run individually.

> **Note:** No single open source repo delivers "rolling P&L with scenarios" out of the box. Plan to combine gmineo's baseline with a simple scenario layer (multiply base forecast by ±X% for best/worst).

---

## #3 Inventory Intelligence (Aging, MOQ, Optimization)

### 1. [Riyaz00shaik/Slooze-Inventory-Analysis](https://github.com/Riyaz00shaik/Slooze-Inventory-Analysis)
- **What it does:** End-to-end inventory optimization: ABC classification to prioritize high-value inventory, EOQ for cost optimization, and reorder point logic using lead time and demand.
- **Why run this:** Most complete match — covers aging classification (ABC) + MOQ/EOQ + reorder signals in one notebook.
- **Stack:** Python, pandas, Jupyter
- **Run it:**
  ```bash
  git clone https://github.com/Riyaz00shaik/Slooze-Inventory-Analysis
  pip install pandas numpy matplotlib
  jupyter notebook
  ```

### 2. [Assem-ElQersh/Inventory-Optimization-Models](https://github.com/Assem-ElQersh/Inventory-Optimization-Models)
- **What it does:** Python library with GUI for inventory optimization — includes EOQ, Wagner-Whitin, Silver-Meal, Least Unit Cost, and Lot-for-Lot models.
- **Why run this:** Has a GUI — useful for demos to the CFO/Procurement team without needing to read code.
- **Stack:** Python, tkinter (GUI)
- **Run it:**
  ```bash
  git clone https://github.com/Assem-ElQersh/Inventory-Optimization-Models
  pip install -r requirements.txt
  python main.py
  ```

### 3. [LarrySnyder/stockpyl](https://github.com/LarrySnyder/stockpyl)
- **What it does:** Academic-grade Python package for inventory optimization. Implements EOQ, newsvendor, Wagner-Whitin, and multi-echelon models with rigorous math.
- **Why run this:** Best documented and most reliable for MOQ/reorder calculations — install as a library and call individual models.
- **Stack:** Python, MIT license
- **Run it:**
  ```bash
  pip install stockpyl
  python -c "from stockpyl.eoq import economic_order_quantity; print(economic_order_quantity(8, 1300, 0.2, 650))"
  ```

---

## #4 Data Foundation (ETL + DWH + Dashboard)

### 1. [Tee-works/bnpl-financial-data-warehouse](https://github.com/Tee-works/bnpl-financial-data-warehouse)
- **What it does:** Full data warehouse solution for a finance company (BNPL). Uses medallion architecture (Bronze → Silver → Gold), dbt for transformations, PostgreSQL as the warehouse, and Streamlit for the dashboard.
- **Why run this:** This is the architecture document in code form — finance domain, medallion layers, dbt modeling, and a working dashboard. Closest to what will be built.
- **Stack:** dbt, PostgreSQL, Streamlit, Python
- **Run it:**
  ```bash
  git clone https://github.com/Tee-works/bnpl-financial-data-warehouse
  # Set up PostgreSQL, configure profiles.yml for dbt
  dbt run
  streamlit run dashboard/app.py
  ```

### 2. [DataWithOjo/ETL_Pipeline_with_Python_and_DBT](https://github.com/DataWithOjo/ETL_Pipeline_with_Python_and_DBT)
- **What it does:** Fully containerized ETL pipeline — Docker orchestration, Python ingestion, dbt transformations, PostgreSQL output with analytics-ready tables.
- **Why run this:** One `docker-compose up` to get a working ETL + DWH environment. Fastest way to validate the data foundation locally.
- **Stack:** Docker, Python, dbt, PostgreSQL
- **Run it:**
  ```bash
  git clone https://github.com/DataWithOjo/ETL_Pipeline_with_Python_and_DBT
  docker-compose up
  ```

---

## #5 AI for AR (Accounts Receivable / Bad Debt)

### 1. [nafiul-araf/Credit-Risk-Modeling-End-to-End-Project](https://github.com/nafiul-araf/Credit-Risk-Modeling-End-to-End-Project)
- **What it does:** Full pipeline from data collection → EDA → preprocessing → model training → deployment. Includes credit risk scoring system powered by ML.
- **Why run this:** End-to-end with deployment — mirrors the AR Engine (risk score → collection prioritization → output).
- **Stack:** Python, scikit-learn, Flask/FastAPI deployment
- **Run it:**
  ```bash
  git clone https://github.com/nafiul-araf/Credit-Risk-Modeling-End-to-End-Project
  pip install -r requirements.txt
  python train.py
  python app.py   # serves the scoring API
  ```

### 2. [anunay1622/bad-debt-prediction](https://github.com/anunay1622/bad-debt-prediction)
- **What it does:** Classification model to predict bad debt from customer/invoice data using Python.
- **Why run this:** Simplest and most direct — useful to validate bad debt prediction logic before integrating into the AR Engine.
- **Stack:** Python 3, scikit-learn
- **Run it:**
  ```bash
  git clone https://github.com/anunay1622/bad-debt-prediction
  pip install -r requirements.txt
  python predict.py
  ```

### 3. [JerBouma/FinanceToolkit](https://github.com/JerBouma/FinanceToolkit)
- **What it does:** Transparent financial analysis toolkit. Includes DSO (Days Sales Outstanding) calculation — a core metric for AR performance.
- **Why run this:** Use as a utility library to calculate DSO and AR turnover ratios alongside the prediction models.
- **Stack:** Python
- **Run it:**
  ```bash
  pip install financetoolkit
  python -c "from financetoolkit import Toolkit; ..."
  ```

---

## Recommended Test-Run Order

| Order | Repo | Reason |
|---|---|---|
| 1 | `Tee-works/bnpl-financial-data-warehouse` | Proves the data foundation works — everything else depends on this |
| 2 | `DataWithOjo/ETL_Pipeline_with_Python_and_DBT` | Fastest DWH setup with Docker if #1 is slow to configure |
| 3 | `Abrar2652/Cash-Flow-Forecast` | Fastest cash forecast demo, notebook-based |
| 4 | `Riyaz00shaik/Slooze-Inventory-Analysis` | Aging + MOQ in one notebook |
| 5 | `nafiul-araf/Credit-Risk-Modeling` | AR bad debt end-to-end with deployment |
| 6 | `gmineo/Financial-Forecasting-in-Python` | P&L baseline to extend with scenarios |

---

## Gaps Not Covered by Existing Repos

| Gap | What to build custom |
|---|---|
| P&L scenario simulation (best/worst/base) | Add a ±% multiplier layer on top of gmineo's forecast output |
| Auto-generate narrative insight (LLM) | Call Claude API with forecast output as context — not available in any OSS repo |
| Automated collection reminders (Email/Zalo) | Wire nafiul-araf's risk scores to an email/Zalo notification script |
| Real-time cash position (not just forecast) | Connect bank API to a simple aggregation script feeding the DWH |

---

*Last updated: 2026-06-17. Repos were identified via GitHub search — verify star count and last commit date before committing to any for production use.*
