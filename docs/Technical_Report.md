# Zippto Night Owl — Technical Report

**India AI Open · Round 2 · Data Analyst (Gen AI)**  
**Dataset:** Zippto Night Owl v1.1  
**Analysis window:** 3 August–22 November 2026  
**Launch date used:** 28 September 2026  
**Currency:** INR

## Executive summary

Zippto's midnight-to-4 AM service has real demand, but it is not contribution-positive under the costs supplied in the brief. Since launch, the service handled **29,343 delivered night orders**, or **16.89%** of all 173,726 since-launch delivered orders. After rider, packaging and all enabled-store night costs, night contribution is **−₹21.52 per order**, compared with **+₹97.17** for day orders.

The weakest night contribution per order is in **Hyderabad (−₹52.14)**, narrowly followed by **Gurugram (−₹50.65)**. Bengaluru (−₹1.77) and Mumbai (−₹9.41) are closer to break-even. All 896 enabled store-nights in the observation window had at least one order, so the data does not support describing the problem as empty stores.

Free delivery increased night orders per assigned customer by **14.85%**. However, it reduced night variable contribution per assigned customer by **₹12.48** (95% confidence interval −₹14.16 to −₹10.80). More order volume did not create better unit economics. The recommendation is to pause blanket free delivery and test targeted pricing, basket thresholds and operating-hour/capacity changes with a controlled design.

## 1. Data quality and cleaning

The source contains 340,249 raw order rows. The pipeline standardises timestamps and joins city through the store dimension before deduplicating order IDs. It then excludes test orders, keeps delivered orders for the requested business metrics, and links negative refund rows to the parent order.

| Check | Result | Treatment |
|---|---:|---|
| Raw rows | 340,249 | Starting file |
| Repeated order IDs | 3,702 extra rows | One row retained per ID; no conflicting duplicate groups after normalisation |
| Exact raw duplicate rows | 1,133 | Independently counted before logical-ID de-duplication |
| Non-canonical city labels | 102,359 rows | Normalised through the store dimension; 0 store/order city mismatches |
| UTC-stamped timestamps | 102,224 | Convert `Z` timestamps from UTC to IST (+05:30) |
| Unmarked app timestamps | 238,025 | Treat as local IST timestamps |
| Raw test rows / distinct test IDs | 917 / 900 | Exclude test orders from business metrics |
| Test delivered rows excluded | 870 | Excluded from Q1–Q12 delivered-order analysis |
| Refund rows | 10,005 unique non-test rows | Remove `-R` suffix and link to original order; 0 unmatched |
| Delivered rows missing delivery minutes | 0 | On-time calculation is complete for the cleaned delivered cohort |

After de-duplication, the data has 317,851 delivered rows, 10,005 refund rows and 8,691 cancelled rows. The 870 test-delivered rows are excluded, leaving **316,981 valid delivered orders**.

### Timestamp issue found and fixed

The source mixes timestamps with a trailing `Z` and timestamps without a timezone suffix. A strict timestamp parse can infer one format and silently turn rows in the other format into missing values. The final pipeline parses using mixed formats, explicitly converts only `Z` rows by +05:30, and asserts that no timestamps remain missing. This reproduces the correct launch-period population of 173,726 delivered orders and 29,343 night orders.

### Refund linkage

Refund rows have negative GMV and an ID ending in `-R`. The suffix is removed to link the refund to its delivered parent order. Refund GMV is attributed to the original order's city and time cohort, not the separate refund-row timestamp. This is essential for city net GMV and night/day refund rates.

## 2. Answers to the 12 business questions

All answers use unique, non-test delivered orders. Night means 00:00–03:59 IST. Since launch means 28 September 2026 onward.

| # | Required answer | Result |
|---:|---|---|
| 1 | Cleaned delivered orders, all 16 weeks | **316,981** |
| 2 | Net GMV by city since launch | Bengaluru ₹32,123,771.74; Mumbai ₹29,164,027.49; Gurugram ₹17,017,372.66; Hyderabad ₹16,815,852.52 |
| 3 | Night share of since-launch delivered orders | **16.89%** |
| 4 | Night / day AOV (gross GMV) | **₹475.08 / ₹575.30** |
| 5 | Night / day on-time delivery | **80.31% / 66.58%** |
| 6 | Night / day contribution per order | **−₹21.52 / +₹97.17** |
| 7 | City with most negative night contribution | **Hyderabad, −₹52.14 per order** |
| 8 | Night repeat rate | **85.72%** |
| 9 | Night / day refund rate | **2.72% / 1.81%** |
| 10 | Duplicate order rows removed | **3,702** |
| 11 | Raw UTC-stamped rows | **102,224** |
| 12 | Night orders per assigned user; free-delivery lift | **0.7467 free vs 0.6501 control; +14.85% lift** |

The exact query for each answer is in [`../sql/answers.sql`](../sql/answers.sql); a business-readable answer sheet is in [`answers.md`](answers.md).

### Q2. City net GMV ranking

| Rank | City | Delivered orders | Gross GMV | Refund GMV | Net GMV |
|---:|---|---:|---:|---:|---:|
| 1 | Bengaluru | 58,749 | ₹32,768,928.70 | ₹645,156.96 | **₹32,123,771.74** |
| 2 | Mumbai | 53,326 | ₹29,750,190.00 | ₹586,162.51 | **₹29,164,027.49** |
| 3 | Gurugram | 31,009 | ₹17,351,666.92 | ₹334,294.26 | **₹17,017,372.66** |
| 4 | Hyderabad | 30,642 | ₹17,133,019.82 | ₹317,167.30 | **₹16,815,852.52** |

![Net GMV by city](images/net_gmv_city.svg)

## 3. Unit economics and city opportunity

The supplied cost sheet defines net revenue as:

`22% × (GMV − discount) + delivery fee`

Variable contribution is net revenue minus rider cost and ₹7 packaging cost per delivered order. Night-store fixed cost is ₹2,300 per enabled store per night.

There are **16 enabled stores** over **56 calendar nights**: 896 store-nights and total fixed cost of **₹2,060,800**. The cost ledger is generated as the full store × date grid. It includes a row even when a store-night has zero orders; any such cost would still be included in the aggregate margin calculation. In this dataset, the audit finds **0 zero-order store-nights**.

Each city has four enabled stores, which means ₹515,200 fixed night cost per city. Contribution per city is calculated as:

`(city night variable contribution − all city store-night fixed costs) ÷ city night orders`

| City | Night orders | Variable contribution | Fixed store cost | Total contribution | Margin / night order |
|---|---:|---:|---:|---:|---:|
| Bengaluru | 10,070 | ₹497,384.28 | ₹515,200 | −₹17,815.72 | **−₹1.77** |
| Mumbai | 8,973 | ₹430,778.42 | ₹515,200 | −₹84,421.58 | **−₹9.41** |
| Gurugram | 5,239 | ₹249,820.05 | ₹515,200 | −₹265,379.95 | **−₹50.65** |
| Hyderabad | 5,061 | ₹251,303.83 | ₹515,200 | −₹263,896.17 | **−₹52.14** |

![Night contribution by city](images/city_night_margin.svg)

### M2. City × hour-band unit economics

The city/hour analysis uses the same supplied formula. Day store cost is zero; night store cost is allocated at the store-night level. The city totals reconcile to the overall day/night margin, while the main Q6/Q7 queries use the complete fixed-cost ledger.

| City | Day orders | Day CM / order | Night orders | Night CM / order |
|---|---:|---:|---:|---:|
| Bengaluru | 48,679 | **₹96.98** | 10,070 | **−₹1.77** |
| Mumbai | 44,353 | **₹97.14** | 8,973 | **−₹9.41** |
| Gurugram | 25,770 | **₹97.63** | 5,239 | **−₹50.65** |
| Hyderabad | 25,581 | **₹97.14** | 5,061 | **−₹52.14** |

**Per-order cost build-up:** Day net revenue ranges from ₹138.80 to ₹139.44, rider cost is ₹34.80–₹34.82, packaging is ₹7.00, and night-store cost is zero. At night, net revenue ranges from ₹112.68 to ₹114.65, rider cost is ₹58.00, packaging is ₹7.00, and allocated night-store cost ranges from ₹51.16 to ₹101.80 per order by city.

The full 24-hour M1 output and all 88 city-hour M2 rows are available as `outputs/hour_unit_economics.csv` and `outputs/city_hour_unit_economics.csv`.

### Night demand by hour

| Hour (IST) | Night orders | Share of night orders |
|---:|---:|---:|
| 00:00–00:59 | 12,281 | 41.85% |
| 01:00–01:59 | 8,796 | 29.98% |
| 02:00–02:59 | 5,303 | 18.07% |
| 03:00–03:59 | 2,963 | 10.10% |

About 71.8% of night orders arrive in the first two hours. A narrower operating-hours pilot is reasonable to test, but the data alone does not prove that the later period should be removed.

![Night orders by hour](images/night_orders_by_hour.svg)

### Refund sensitivity

The primary Q6 answer follows the exact net-revenue formula in the supplied cost sheet. That formula does not explicitly say to reduce the 22% goods-margin calculation by refunded GMV. As a separate sensitivity, applying the 22% goods margin to GMV after linked refunds changes night/day contribution to **−₹24.36 / +₹94.88**. The negative night conclusion does not change.

## 4. Free-delivery experiment

The experiment analysis uses all 42,000 assigned customers, including customers with zero night orders. The denominator is the assignment population rather than only customers who ordered.

| Measure | Free delivery | Control |
|---|---:|---:|
| Assigned users | 21,098 | 20,902 |
| Night orders | 15,754 | 13,589 |
| Night orders per assigned user | 0.7467 | 0.6501 |
| Users with 1+ night order | 21.53% | 21.18% |
| Night variable contribution per assigned user | ₹27.82 | ₹40.30 |
| Night AOV | ₹475.54 | ₹474.54 |
| Day orders per assigned user | 3.4539 | 3.4213 |

**Frequency:** Night orders per assigned user increased by 0.0966 (95% CI +0.0670 to +0.1262; p < 0.001), a **14.85% relative lift**.

**Conversion:** The +0.35 percentage-point difference in customers with at least one night order is not statistically clear (95% CI −0.43 to +1.14 pp; p = 0.377).

**Contribution:** Night variable contribution per assigned user was **₹12.48 lower** in free delivery (95% CI −₹14.16 to −₹10.80; p < 0.001). The additional order frequency did not translate into better variable contribution.

**AOV and daytime orders:** Night AOV differed by +₹0.99 (95% CI −₹4.21 to +₹6.19; p = 0.708). Day orders per assigned user differed by +0.0326 (95% CI −0.0260 to +0.0912; p = 0.275). Neither difference is statistically clear.

Pre-launch balance checks are consistent with successful randomisation: prior orders per user were 3.4076 versus 3.4141 (p = 0.826); prior GMV per user was ₹1,961.78 versus ₹1,972.91 (p = 0.534); city mix chi-square p = 0.492.

The relative free-delivery night-order rate lift fell from **+36.57% in week 1** to **−0.03% in week 8**. This is consistent with the response fading over time; it does not prove novelty was the only cause.

![Weekly experiment response](images/experiment_weekly.svg)

## 5. Bonus findings

**Daytime habit check.** Customers who placed at least one night order averaged 3.439 day orders, versus 3.437 among customers with no night order. The difference was +0.002 (95% CI −0.069 to +0.073; p = 0.960). This descriptive comparison does not show a measurable daytime-order habit uplift and is not a causal estimate.

**Four-week night demand outlook.** A straight-line OLS trend fitted to eight observed post-launch weekly night-order totals produces planning values of **3,436, 3,384, 3,332 and 3,281** for weeks 9–12, or **13,433** total. A flat recent-four-week average gives 14,280. With only eight post-launch observations, this is a simple planning baseline, not a reliable long-range forecast.

**Ask-the-data.** The dashboard includes deterministic, supported question patterns for profitability, city economics, experiment results, refunds, repeat rate, service quality, AOV, demand share and data cleaning. Unsupported questions receive a scope explanation rather than a fabricated answer.

## 6. Recommendation

1. **Do not expand blanket free night delivery yet.** Order frequency rose, but variable contribution per assigned customer fell significantly.
2. **Test targeted fees and minimum-basket rules.** Make contribution per assigned user the primary experiment outcome, with conversion, AOV and repeat as guardrails.
3. **Pilot operating-hour/capacity changes in Hyderabad and Gurugram.** Both have the weakest night contribution. Test local changes and monitor on-time delivery before considering closures.
4. **Optimise Bengaluru and Mumbai rather than applying one policy everywhere.** Their night contribution is much closer to break-even.
5. **Maintain a balanced scorecard.** Monitor contribution per order, orders per assigned user, repeat rate, refunds and delivery quality together.

A simple fee slider in the dashboard shows the arithmetic fee needed to bridge the current average night contribution gap (about ₹21.52). It assumes demand and all other costs stay unchanged and must not be treated as an elasticity estimate or a recommended price.

## 7. AI use, SQL validation and limitations

### AI judgment

AI assisted with analysis planning, code drafting and explaining options. It did not replace verification. One early AI-generated interpretation incorrectly treated Hyderabad and Gurugram as having zero-order store-nights and suggested store closures. The full enabled-store × calendar-night ledger showed that all **896 of 896** store-nights had orders. We rejected the closure recommendation and reframed the issue as lower utilisation per store-night, with controlled local pilots as the next step.

A first timestamp-parsing approach also risked treating the mixed source as one format. Checking parse failures, source-system counts and the launch-period order population exposed the problem before the final run. The pipeline now parses mixed formats, converts only timestamps explicitly marked `Z` from UTC to IST, treats unmarked app timestamps as IST, and asserts zero parse failures. City aliases, duplicate groups and refund joins are audited; unmatched refunds and conflicting duplicate groups are both zero. The 14 SQL statements were executed against the SQLite tables generated by the final Python pipeline.

The dashboard's Q&A panel uses a defined set of grounded answers from verified data and clearly declines unsupported questions. It does not claim to be a free-form LLM response.

### SQL execution

`sql/answers.sql` contains 12 required answers and two supporting analyses. The completed run executes **all 14 SQL statements** in SQLite and stores query outputs in `outputs/dashboard_data.json`. The database is generated locally at `outputs/zippto_analysis.sqlite` and is intentionally not committed; the cleaned summary outputs are committed so the dashboard can start without the raw ZIP.

### Limitations

- The contribution measure includes only the rider, packaging and night-store costs provided in the dataset. It is not complete company profit.
- The refund adjustment is ambiguous in the provided net-revenue equation; therefore the primary answer follows that equation and a refund-adjusted sensitivity is shown separately.
- The experiment covers eight post-launch weeks. Longer-term demand and treatment effects remain uncertain.
- The weekly treatment-effect convergence is descriptive; it does not prove the mechanism.
- The fee scenario is static arithmetic and does not model price elasticity, customer churn, competitive response or operational changes.
- A decision to close or shorten store operations requires operational and service-quality checks beyond this dataset.

## 8. Reproducibility

From the repository root:

```bash
python -m pip install -r requirements.txt
python analyze.py --input /path/to/zippto_night_owl_v1.1.zip
streamlit run app.py
```

The pipeline creates:

- `outputs/dashboard_data.json.gz` — compressed dashboard data, all SQL results and experiment statistics;
- `outputs/answer_table.csv` — answers to the 12 official questions;
- `outputs/q2_net_gmv_by_city.csv` — Q2 city ranking;
- `outputs/city_night_margin.csv` — city night economics;
- `outputs/experiment_results.csv` and `outputs/weekly_experiment.csv` — experiment outputs;
- `outputs/dashboard_drilldown.csv` and `outputs/customer_filter_detail.csv.xz` — filterable dashboard and repeat-rate data;
- `outputs/hour_unit_economics.csv` and `outputs/city_hour_unit_economics.csv` — M1/M2 detail;
- `outputs/data_quality.csv` and `outputs/store_night_costs.csv` — audit tables;
- `outputs/zippto_analysis.sqlite` — SQLite database used to execute the SQL.

The repository also includes tests for the verified outputs and a GitHub Actions workflow for regression checks.