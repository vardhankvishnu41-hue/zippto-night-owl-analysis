# AI walkthrough preparation (20 minutes)

## 1. Business problem and recommendation (2 minutes)

Night delivery is not contribution-positive under the supplied cost sheet: -₹21.52 per order versus +₹97.17 by day. Pause blanket free delivery, preserve service while running controlled pricing and operating-hour pilots, and avoid immediate store closures.

## 2. Cleaning decisions (4 minutes)

- 340,249 raw order rows; 3,702 extra rows removed after normalising order IDs and dimensions; no conflicting duplicate groups.
- 102,359 city labels were non-canonical; the store dimension supplies the canonical city, and no store/city mismatch remained.
- 102,224 timestamps carried `Z` and were converted from UTC to IST; unmarked app timestamps were already IST. Mixed-format parsing and zero-NaT checks prevent silent row loss.
- 917 raw test rows represented 900 distinct test orders; 870 delivered test rows were excluded.
- 10,005 negative refund rows ending `-R` were linked to parent orders; no unmatched refunds. Refunds are attributed to the original order's date/city/time cohort.

## 3. Contribution build-up (4 minutes)

Net revenue = 22% × (GMV - discount) + delivery fee. Variable contribution subtracts rider cost and ₹7 packaging. The full enabled-store × date ledger includes all 896 store-nights at ₹2,300 each, totalling ₹2,060,800. Q6/Q7 subtract the full ledger, not just store-nights with orders.

Night is -₹21.52/order; day is +₹97.17/order. Hyderabad is -₹52.14, Gurugram -₹50.65, Mumbai -₹9.41 and Bengaluru -₹1.77. All 896 store-nights had demand, so the issue is weak utilisation rather than empty nights.

## 4. Experiment design and interpretation (5 minutes)

The assignment table contains 42,000 users (21,098 free delivery; 20,902 control). Keep all assigned users, including zero-order users, in the denominator. Night orders/user rose from 0.6501 to 0.7467 (+14.85%, 95% CI for difference +0.0670 to +0.1262, p<0.001). Night variable contribution/user fell by ₹12.48 (95% CI -₹14.16 to -₹10.80, p<0.001). Conversion and AOV did not show significant changes. Weekly order lift narrowed from +36.57% in week 1 to -0.03% in week 8; this is consistent with a fading response, not proof of novelty as the sole cause.

## 5. Dashboard and SQL (3 minutes)

Show the filters for city, hour band, launch week and experiment group. The filtered view recalculates orders, gross GMV, AOV, contribution/order, repeat rate and on-time percentage; the drill-down table shows city × hour × week × group. `sql/answers.sql` contains 12 required queries plus M1/M2 support queries; all 14 execute in SQLite through `analyze.py`.

## 6. AI judgment and limitations (2 minutes)

An early AI-generated closure suggestion assumed zero-order store-nights in Hyderabad and Gurugram. The explicit 896-row store-night ledger disproved it. We rejected the suggestion. Contribution is not full accounting profit; only eight post-launch weeks are available; the fee slider is static arithmetic; the forecast is a short-history planning baseline.