# Zippto Night Owl — Unit Economics Analysis

India AI Open, Round 2 — Data Analyst (Gen AI)

## Business question
Is midnight-to-4 AM delivery sustainable, and does free delivery improve economics?

## Findings
- 316,981 valid delivered orders across 16 weeks after cleaning.
- Since launch, night orders represent 16.89% of delivered orders.
- Contribution per order: night −₹21.52 versus day +₹97.17, using supplied costs.
- Hyderabad has the lowest night contribution per order (−₹52.14).
- Free delivery increased night orders per assigned user by approximately 14.85%; assess contribution and uncertainty before expanding.

## Recommendation
Test targeted pricing and operating-hour changes rather than shutting down the service. Monitor contribution, demand, retention and delivery quality. These are contribution estimates, not full accounting profit.

## Method
Standardise city names and timestamps, deduplicate orders, exclude test orders, and link refunds to original orders. Compare day and night since launch (28 September 2026). Analyse the experiment at assigned-user level.

## Dashboard
The repository includes a Streamlit dashboard prototype in `app.py` with summary metrics, a city chart and a fee simulator. To run locally:

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Project status
Dashboard source is included. SQL queries are available in [sql/answers.sql](sql/answers.sql). The [technical report](docs/Technical_Report.md) is available. A live dashboard link is not yet included.
