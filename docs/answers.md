# Zippto Night Owl — 12 business answers

**Dataset:** India AI Open Round 2 Data Analyst, v1.1  
**Cohort:** unique, non-test delivered orders.  
**Night:** 00:00–03:59 IST. **Since launch:** 28 September 2026 onward.

The SQL in [`../sql/answers.sql`](../sql/answers.sql) is the executable source for every result below. Each answer row refers to the query with the same Q-number. The pipeline runs all 12 queries against SQLite and saves the result in `outputs/dashboard_data.json`.

| # | Business question | Verified answer |
|---:|---|---|
| 1 | Cleaned delivered orders, all 16 weeks | **316,981** |
| 2 | Net GMV by city since launch | **Bengaluru ₹32,123,771.74**; **Mumbai ₹29,164,027.49**; **Gurugram ₹17,017,372.66**; **Hyderabad ₹16,815,852.52** |
| 3 | Night share of since-launch orders | **16.89%** (29,343 of 173,726) |
| 4 | Average order value, night / day | **₹475.08 / ₹575.30** |
| 5 | On-time delivery, night / day | **80.31% / 66.58%** |
| 6 | Contribution margin per order, night / day | **−₹21.52 / +₹97.17** |
| 7 | City with most negative night margin | **Hyderabad: −₹52.14 per night order** (5,061 orders) |
| 8 | Night repeat rate | **85.72%** (customers with 2+ night orders / customers with 1+ night order) |
| 9 | Refund rate, night / day | **2.72% / 1.81%** of gross GMV |
| 10 | Duplicate order rows removed | **3,702 extra rows** (one retained row per repeated order ID) |
| 11 | Raw rows stamped UTC | **102,224** |
| 12 | Night orders per assigned user; free-delivery lift | **Free delivery 0.7467** (15,754 / 21,098); **control 0.6501** (13,589 / 20,902); **+14.85% relative lift** |

## Q2 — City ranking detail

| Rank | City | Delivered orders since launch | Gross GMV | Refunded GMV | Net GMV |
|---:|---|---:|---:|---:|---:|
| 1 | Bengaluru | 58,749 | ₹32,768,928.70 | ₹645,156.96 | **₹32,123,771.74** |
| 2 | Mumbai | 53,326 | ₹29,750,190.00 | ₹586,162.51 | **₹29,164,027.49** |
| 3 | Gurugram | 31,009 | ₹17,351,666.92 | ₹334,294.26 | **₹17,017,372.66** |
| 4 | Hyderabad | 30,642 | ₹17,133,019.82 | ₹317,167.30 | **₹16,815,852.52** |

## Contribution calculation used for Q6 and Q7

The supplied cost sheet defines net revenue as `22% × (GMV − discount) + delivery fee`. Variable contribution is then net revenue minus rider cost and ₹7 packaging cost per delivered order. Night-store fixed cost is ₹2,300 per enabled store per night.

There are **16 night-enabled stores × 56 calendar nights = 896 store-nights**, for total fixed cost **₹2,060,800**. Every one of the 896 store-nights had at least one order in this dataset. Each city has four enabled stores, so its fixed night cost is ₹515,200. City contribution is calculated by subtracting all city store-night fixed cost from that city's night variable contribution and dividing by the city's night orders.

| City | Night orders | Variable contribution | Fixed cost | Total contribution | Contribution / order |
|---|---:|---:|---:|---:|---:|
| Bengaluru | 10,070 | ₹497,384.28 | ₹515,200 | −₹17,815.72 | **−₹1.77** |
| Mumbai | 8,973 | ₹430,778.42 | ₹515,200 | −₹84,421.58 | **−₹9.41** |
| Gurugram | 5,239 | ₹249,820.05 | ₹515,200 | −₹265,379.95 | **−₹50.65** |
| Hyderabad | 5,061 | ₹251,303.83 | ₹515,200 | −₹263,896.17 | **−₹52.14** |

The Q6 and Q7 SQL uses the complete store-night ledger, so it still subtracts a fixed charge if a future dataset contains a store-night with zero orders. The fact that all 896 store-nights are occupied here is a measured result, not a hard-coded assumption.

## Experiment detail

All **42,000 assigned customers** are retained in the analysis, including customers who placed zero night orders. The free-delivery group recorded 15,754 night orders for 21,098 assigned users; control recorded 13,589 for 20,902 users. The lift is based on night orders per assigned user, not orders per buyer.

| Measure | Free delivery | Control | Difference / evidence |
|---|---:|---:|---|
| Night orders per assigned user | 0.7467 | 0.6501 | +14.85% relative lift; Welch 95% CI for mean difference +0.0670 to +0.1262 orders/user; p < 0.001 |
| Users with 1+ night order | 21.53% | 21.18% | +0.35 percentage points; 95% CI −0.43 to +1.14 pp; p = 0.377 |
| Night variable contribution per assigned user | ₹27.82 | ₹40.30 | −₹12.48; Welch 95% CI −₹14.16 to −₹10.80; p < 0.001 |
| Day orders per assigned user | 3.4539 | 3.4213 | +0.0326; 95% CI −0.0260 to +0.0912; p = 0.275 |

Pre-launch group balance checks do not show material differences: prior orders per user were 3.4076 (free delivery) and 3.4141 (control), p = 0.826; prior GMV per user was ₹1,961.78 and ₹1,972.91, p = 0.534; city mix chi-square p = 0.492. The observed free-delivery order-rate lift narrowed from +36.57% in the first launch week to approximately zero (−0.03%) in week 8. This trend is consistent with a fading response but does not identify novelty as the only cause.

## Query notes

- Q2 and Q9 link each `-R` refund row to its parent order and assign the refund to the original order's date, city and night/day cohort.
- Q6/Q7 use the full `store_night_costs` table, generated for all enabled stores and all calendar nights from launch to the last complete operating date.
- Q10 counts extra raw rows removed after the first row for each `order_id`; it is not a count of distinct duplicated IDs.
- Q12 left-joins order counts to the full assignment table so zero-order users remain in the denominator.
- Refund-adjusted contribution is a separate sensitivity only. The primary contribution answer follows the exact supplied net-revenue formula, which does not explicitly prescribe deducting refunds from the goods margin.

## M2 — Unit economics by city and hour band

The supporting SQL M1 and M2 outputs are saved as `outputs/hour_unit_economics.csv` and `outputs/city_hour_unit_economics.csv`. The contribution shown below uses store-night cost allocated to each order at its store and date. Q6/Q7 separately use the complete store-night ledger, including any zero-order store-nights.

| City | Band | Orders | AOV | Net revenue / order | Rider / order | Packaging / order | Allocated night-store / order | Contribution / order |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Bengaluru | Day | 48,679 | ₹574.42 | ₹138.80 | ₹34.81 | ₹7.00 | ₹0.00 | **₹96.98** |
| Bengaluru | Night | 10,070 | ₹477.32 | ₹114.39 | ₹58.00 | ₹7.00 | ₹51.16 | **−₹1.77** |
| Mumbai | Day | 44,353 | ₹575.08 | ₹138.96 | ₹34.82 | ₹7.00 | ₹0.00 | **₹97.14** |
| Mumbai | Night | 8,973 | ₹472.94 | ₹113.01 | ₹58.00 | ₹7.00 | ₹57.42 | **−₹9.41** |
| Gurugram | Day | 25,770 | ₹577.50 | ₹139.44 | ₹34.81 | ₹7.00 | ₹0.00 | **₹97.63** |
| Gurugram | Night | 5,239 | ₹471.39 | ₹112.68 | ₹58.00 | ₹7.00 | ₹98.34 | **−₹50.65** |
| Hyderabad | Day | 25,581 | ₹575.15 | ₹138.94 | ₹34.80 | ₹7.00 | ₹0.00 | **₹97.14** |
| Hyderabad | Night | 5,061 | ₹478.21 | ₹114.65 | ₹58.00 | ₹7.00 | ₹101.80 | **−₹52.14** |

Night contribution per order by hour across all cities is −₹21.24 at 00:00, −₹21.84 at 01:00, −₹21.55 at 02:00 and −₹21.68 at 03:00. Detailed 24-hour and city-hour results are in the two CSVs above.

## Experiment additions and bonus findings

### Conversion and AOV significance

| Measure | Free delivery | Control | Difference | 95% CI | p-value |
|---|---:|---:|---:|---:|---:|
| Customers with 1+ night order | 21.53% | 21.18% | +0.35 pp | −0.43 to +1.14 pp | 0.377 |
| Night AOV | ₹475.54 | ₹474.54 | +₹0.99 | −₹4.21 to +₹6.19 | 0.708 |

Neither conversion nor AOV has a statistically clear treatment effect in this test. This contrasts with the significant increase in night orders per assigned user and the significant reduction in night variable contribution per assigned user.

- **Night AOV:** free delivery ₹475.54 vs control ₹474.54; difference +₹0.99, customer-clustered delta-method 95% CI −₹4.21 to +₹6.19; p = 0.708. No clear AOV effect.
- **Night conversion:** 21.53% free vs 21.18% control; difference +0.35 percentage points, 95% CI −0.43 to +1.14 pp; p = 0.377. No clear conversion effect.
- **Daytime habit bonus:** customers with 1+ night order averaged 3.439 day orders per assigned customer, versus 3.437 among those with no night order; difference +0.002 (95% CI −0.069 to +0.073; p = 0.960). No evidence of a daytime-order habit uplift in this comparison.
- **Four-week forecast bonus:** an OLS straight-line trend on eight weekly night-order totals gives 3,436, 3,384, 3,332 and 3,281 orders in weeks 9–12, or **13,433 total**. A flat recent-four-week average gives 14,280. This is only a short-history planning baseline.
- **Ask-the-data bonus:** the dashboard answers supported business questions from the verified analysis and clearly declines unsupported requests rather than inventing values.