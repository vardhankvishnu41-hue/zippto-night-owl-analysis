# Final data-verification record

This record was generated from the supplied India AI Open Zippto Night Owl v1.1 dataset. It is separate from the dashboard's display layer and records the independent checks that must remain reproducible.

## Data quality

| Audit | Verified result | Treatment |
|---|---:|---|
| Raw order rows | 340,249 | Source population |
| Extra duplicate order rows | 3,702 | Remove repeated IDs after city/time normalisation |
| Exact raw duplicate rows | 1,133 | Separate diagnostic before logical ID de-duplication |
| Conflicting duplicate groups | 0 | No conflicting logical groups after normalisation |
| Non-canonical city labels | 102,359 | Use the store dimension to map aliases to four canonical cities |
| Raw timestamps with `Z` | 102,224 | Convert UTC to IST |
| Unmarked app timestamps | 238,025 | Treat as IST |
| Timestamp parse failures | 0 | Mixed-format parse and explicit timezone logic |
| Raw test rows / unique test IDs | 917 / 900 | Exclude test orders |
| Delivered test rows excluded | 870 | Excluded from cleaned business metrics |
| Linked non-test refund rows | 10,005 | Remove `-R` suffix and link to parent order |
| Unmatched refunds | 0 | All refund rows linked |
| Delivered orders missing delivery duration | 0 | On-time measure is complete for cleaned delivered records |
| Clean delivered orders | 316,981 | Unique, non-test delivered orders |

## Core answers

| Official question | Verified answer |
|---|---|
| Q1 Clean delivered orders | 316,981 |
| Q2 Net GMV by city | Bengaluru ₹32,123,771.74; Mumbai ₹29,164,027.49; Gurugram ₹17,017,372.66; Hyderabad ₹16,815,852.52 |
| Q3 Night share since launch | 16.89% (29,343 of 173,726) |
| Q4 Night/day AOV | ₹475.08 / ₹575.30 |
| Q5 Night/day on-time | 80.31% / 66.58% |
| Q6 Night/day contribution | -₹21.52 / +₹97.17 per order |
| Q7 Weakest night city | Hyderabad, -₹52.14 per order |
| Q8 Night repeat rate | 85.72% |
| Q9 Night/day refund rate | 2.72% / 1.81% |
| Q10 Duplicate rows removed | 3,702 extra rows |
| Q11 Raw UTC rows | 102,224 |
| Q12 Night orders per assigned user | Free 0.7467; control 0.6501; lift +14.85% |

## Margin and experiment validation

There are 16 night-enabled stores across 56 nights, yielding 896 store-nights. Every store-night had at least one order. The complete fixed-cost ledger is ₹2,060,800 at ₹2,300 per enabled store-night. Each city has ₹515,200 of fixed store-night cost. City night contribution per order is Bengaluru -₹1.77, Mumbai -₹9.41, Gurugram -₹50.65 and Hyderabad -₹52.14.

Experiment assignment includes all 42,000 customers: 21,098 free-delivery and 20,902 control. Night variable contribution per assigned user is ₹27.82 versus ₹40.30 (difference -₹12.48; 95% CI -₹14.16 to -₹10.80; p<0.001). Conversion difference is +0.35 pp (95% CI -0.43 to +1.14; p=0.377). Night AOV difference is +₹0.99 (customer-clustered 95% CI -₹4.21 to +₹6.19; p=0.708).

## Execution status

- 12 required SQL answers plus M1 and M2 supporting queries executed successfully in SQLite (14/14).
- The regression suite passes; the dashboard repeat-rate filter data is checked to reproduce Q8 when Night is selected across all weeks, cities and experiment groups.
- `outputs/zippto_analysis.sqlite` is generated locally and ignored by Git; compact SQL outputs, dashboard data and compressed customer-level repeat-rate detail are versioned.
- Run `python analyze.py --input /path/to/zippto_night_owl_v1.1.zip` to reproduce all generated outputs.