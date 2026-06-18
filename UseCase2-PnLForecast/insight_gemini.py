"""
Auto-generate a narrative insight for the P&L forecast using Gemini.

Python computes the actual numbers (deltas, % changes) first — Gemini is
only asked to phrase those pre-computed facts in plain English, never to
do the math itself. This avoids the model inventing/mis-stating figures.

Setup:
    1. Get a free API key: https://aistudio.google.com -> "Get API key"
    2. Copy .env.example to .env and paste your key into it (never commit .env)
    3. python insight_gemini.py
"""

import os
import sys
import pandas as pd
from dotenv import load_dotenv
from google import genai

# Avoid UnicodeEncodeError when printing Vietnamese text on Windows consoles
sys.stdout.reconfigure(encoding="utf-8")

load_dotenv()
API_KEY = os.environ.get("GEMINI_API_KEY")
if not API_KEY:
    raise SystemExit("Set GEMINI_API_KEY in a .env file first (see .env.example).")

forecast = pd.read_csv("output/pnl_forecast_6m.csv")

# ── Python computes the facts — Gemini only narrates them ──────────────────
base_total = forecast["net_income"].sum()
worst_total = forecast["net_income_worst"].sum()
best_total = forecast["net_income_best"].sum()
worst_gap_pct = (worst_total - base_total) / base_total * 100
best_gap_pct = (best_total - base_total) / base_total * 100
first_month = forecast["period"].iloc[0]
last_month = forecast["period"].iloc[-1]
loss_months = forecast[forecast["net_income"] < 0]

facts = f"""
Forecast period: {first_month} to {last_month} (6 months)
Base case total net income: {base_total:,.0f}
Best case total net income: {best_total:,.0f} ({best_gap_pct:+.1f}% vs base)
Worst case total net income: {worst_total:,.0f} ({worst_gap_pct:+.1f}% vs base)
Months with a projected loss in the base case: {len(loss_months)}
"""

prompt = f"""You are a financial analyst writing a 3-sentence executive summary
for a CFO based ONLY on the facts below. Do not invent any numbers not given here.
Do not perform any calculations - only restate and interpret the given figures.

FACTS:
{facts}

Write the summary in Vietnamese, plain business language, no jargon.
"""

client = genai.Client(api_key=API_KEY)
response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents=prompt,
)

print("=== Facts given to the model ===")
print(facts)
print("=== Gemini-generated insight ===")
print(response.text)
