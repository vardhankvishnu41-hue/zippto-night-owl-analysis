# Zippto Night Owl — Night Delivery Unit Economics

**India AI Open · Round 2 · Data Analyst (Gen AI)**

An interactive, decision-focused dashboard and reproducible Python/SQLite analysis answering the 12 questions in the Zippto Night Owl v1.1 brief.

## Executive finding

Night delivery accounts for **29,343 delivered orders (16.89%)** since launch, but contributes **−₹21.52 per order** after the supplied rider, packaging and night-store costs. Day contribution is **+₹97.17 per order**. Hyderabad has the weakest night contribution (**−₹52.14/order**), closely followed by Gurugram (**−₹50.65/order**).

The free-delivery experiment increased night orders per assigned user by **14.85%**, but reduced night variable contribution per assigned user by **₹12.48**. The recommendation is to pause blanket free delivery and test targeted fees, basket thresholds and local operating changes.

## Start the dashboard

The verified dashboard payload and filter tables are included in compressed form under `outputs/`, so the dashboard can run without downloading the source dataset again.

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

## Re-run the analysis from the contest dataset

Download or place the official `zippto_night_owl_v1.1.zip` file locally, then run:

```bash
python analyze.py --input /path/to/zippto_night_owl_v1.1.zip
```

You can also pass a directory containing `orders.csv`, `customers.csv`, `stores.csv`, `riders.csv`, `experiment_assignment.csv`, `cost_sheet.json` and `cost_rider_by_hour.csv`.

The pipeline:

1. Parses mixed timestamp formats; converts timestamps ending in `Z` from UTC to IST and treats unmarked app timestamps as IST.
2. Normalises city using the store dimension and checks for city/store mismatches.
3. Removes repeated order IDs, excludes test orders and keeps delivered orders for the business analysis.
4. Links negative refund rows ending in `-R` to their original delivered orders.
5. Builds a complete enabled-store × calendar-night fixed-cost ledger, including zero-order store-nights.
6. Creates a local SQLite database and executes all 12 required SQL answers plus 2 supporting queries.
7. Writes the verified dashboard data, answer tables, city summaries, experiment results and data-quality audit into `outputs/`.

## Key files

| File | Purpose |
|---|---|
| `app.py` | Streamlit dashboard with city, hour-band, week and experiment-group filters; filtered orders, GMV, AOV, contribution, repeat rate, on-time rate and drill-down |
| `analyze.py` | Reproducible data-cleaning and analysis pipeline |
| `sql/answers.sql` | 12 business-answer queries plus 2 supporting queries; SQLite-compatible |
| `outputs/dashboard_data.json.gz` | Compressed, precomputed dashboard payload and SQL outputs |
| `outputs/dashboard_drilldown.csv.xz` | Compressed filterable city × hour × week × experiment detail |
| `outputs/customer_filter_detail.parts/` | Numbered compressed data fragments assembled by the app for accurate customer-level filtered repeat rate |
| `outputs/answer_table.csv` | Compact answer table for the 12 brief questions |
| `docs/answers.md` | Business answers, query mapping, city margins and experiment results |
| [`docs/Technical_Report.pdf`](docs/Technical_Report.pdf) / [`Technical_Report.md`](docs/Technical_Report.md) | Public PDF report and editable source |
| [`docs/CFO_OnePager.pdf`](docs/CFO_OnePager.pdf) / [`CFO_OnePager.md`](docs/CFO_OnePager.md) | One-page CFO memo and source |
| [`docs/data-verification.md`](docs/data-verification.md) | Final audit record for cleaning, answers and experiment results |
| [`docs/walkthrough.md`](docs/walkthrough.md) | Preparation notes for the 20-minute AI walkthrough |
| [`docs/DEPLOY_STREAMLIT.md`](docs/DEPLOY_STREAMLIT.md) | Exact Streamlit Community Cloud deployment setup |
| `docs/submission_text.md` | Three-line contest submission text and walkthrough outline |
| `tests/` | Regression checks against verified outputs |

## SQL database

The pipeline creates `outputs/zippto_analysis.sqlite`. To rerun the SQL manually:

```bash
sqlite3 outputs/zippto_analysis.sqlite < sql/answers.sql
```

The generated SQLite database is ignored by Git because it is reproducible and larger than the compact summary outputs. The summary JSON/CSVs are versioned so the dashboard works without the raw ZIP.

## Definitions and caveats

- **Night:** 00:00–03:59 IST.
- **Since launch:** 28 September 2026 onward.
- **Contribution:** `22% × (GMV − discount) + delivery fee − rider cost − ₹7 packaging − night-store fixed cost`.
- **Night fixed cost:** ₹2,300 per enabled store-night; all 896 store-nights in this dataset had orders.
- Refunds are linked to original orders for net GMV and refund-rate analysis. Refund-adjusted contribution is reported only as a sensitivity because the brief's primary net-revenue formula does not explicitly specify a refund adjustment.
- Contribution is not full accounting profit. The dashboard's fee slider is a static scenario, not a demand forecast.
- The Q&A panel returns grounded answers for supported topics and declines unsupported questions; it does not claim to be a free-form LLM.

## Validation

The completed analysis executed **14/14 SQL statements** (12 required answers and two supporting summaries) in SQLite. See `outputs/dashboard_data.json.gz` for captured SQL results and `docs/Technical_Report.md` for the row-level cleaning and statistical validation. Run regression tests with:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

## Contest links

- Repository: https://github.com/vardhankvishnu41-hue/zippto-night-owl-analysis
- Report: [Technical report PDF](docs/Technical_Report.pdf)
- CFO memo: [One-page PDF](docs/CFO_OnePager.pdf)
- Live dashboard: deploy with [docs/DEPLOY_STREAMLIT.md](docs/DEPLOY_STREAMLIT.md); Streamlit assigns the final public URL after deployment.