# Dataset verification (v1.1)

Source: contest ZIP orders, stores, experiment assignments and cost files. Checks below were calculated independently in pandas, not by executing the repository SQL.

- Delivered, non-test, unique order IDs: 316,981.
- Since launch: 173,726 delivered; 29,343 night (16.89%).
- Night/day AOV: INR 475.08 / 575.30.
- Night/day on-time: 80.31% / 66.58%.
- Night repeat rate: 85.72%.
- Night/day refund rates: 2.72% / 1.81% (refund IDs linked by removing -R).
- Raw UTC-stamped rows: 102,224.
- Duplicate order IDs: 3,702 extra rows in all raw data; 3,461 extra rows among non-test delivered records. Q10 should state the counting scope.
- Since-launch net GMV: Bengaluru 32,123,771.74; Mumbai 29,164,027.49; Gurugram 17,017,372.66; Hyderabad 16,815,852.52.
- Night/day contribution per order: INR -21.52 / 97.17. Night variable margin 48.71; fixed store cost 16 enabled stores x 56 nights x INR 2,300 = INR 2,060,800.
- City night contribution per order (all enabled store-nights charged to their city): Bengaluru -1.77, Mumbai -9.41, Gurugram -50.65, Hyderabad -52.14. Each city has four enabled stores and INR 515,200 fixed cost.
- Experiment: free delivery 15,754 night orders / 21,098 assigned users; control 13,589 / 20,902. Relative lift 14.85%. Include zero-order assigned users.

## Remaining validation
The SQL file requires the cleaned and audit tables to be built first. These independent checks do not establish that all 12 SQL queries execute successfully. In particular, check Q10 scope and store-night allocation (including zero-order nights) in the executable pipeline, then run all queries and compare outputs. Dashboard deployment and contest submission remain separate steps.
