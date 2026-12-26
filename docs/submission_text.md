# India AI Open — Round 2 submission text

## Three-line build description

I built an interactive Streamlit decision dashboard and a reproducible Python/SQLite analysis for the Zippto Night Owl dataset.  
It cleans mixed UTC/IST timestamps, removes duplicate and test orders, links refunds, answers all 12 business questions and evaluates the free-delivery experiment.  
The key finding is that free delivery lifted night order frequency by 14.85% but reduced night variable contribution per assigned user by ₹12.48; night delivery contributes −₹21.52 per order after the supplied store costs.

## Links to submit

- Repository: https://github.com/vardhankvishnu41-hue/zippto-night-owl-analysis
- Live dashboard: deployment must be completed in Streamlit Community Cloud; use the URL assigned by Streamlit.
- Technical report PDF: `docs/Technical_Report.pdf`
- CFO one-pager PDF: `docs/CFO_OnePager.pdf`
- Supporting answer table: `docs/answers.md`

## Walkthrough outline

1. Start with the business decision: night margin is negative despite higher on-time delivery.
2. Explain mixed timestamp cleaning: app timestamps are IST; legacy rows stamped `Z` are UTC and converted by +05:30. `format="mixed"` avoids silently losing naive timestamps.
3. Show duplicate order ID audit, test-order exclusion, refund linking, and all 896 store-nights in the fixed-cost ledger.
4. Open `sql/answers.sql`; all 12 required queries and two supporting queries are run by the pipeline in SQLite.
5. Explain the experiment denominator: all 42,000 assigned users, including zero-order users.
6. Explain the trade-off: +14.85% night orders/user but −₹12.48 night variable contribution/user for free delivery.
7. State limitations: supplied costs only, eight weeks post-launch, and the scenario slider is not a demand forecast.

## AI use and verification

AI assisted with structuring the analysis, drafting code and explaining alternatives. One early AI interpretation incorrectly suggested Hyderabad and Gurugram had zero-order store-nights and recommended closures; the complete cost ledger showed 896/896 store-nights had orders, so that recommendation was rejected. A strict timestamp parse was also caught by row-count checks and replaced with explicit mixed-format UTC-to-IST handling. The 12 official SQL answers plus two supporting queries were executed against generated SQLite tables. The dashboard's Q&A is grounded in supported calculations and declines unsupported questions.