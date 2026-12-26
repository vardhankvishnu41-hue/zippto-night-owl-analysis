# Zippto Night Owl — Technical Report

<PARSED TEXT FOR PAGE: 1 / 6>
 ZIPPTO NIGHT OWL
 Data Analyst (Gen AI) | India AI Open Round 2

 Business question: Are orders placed between midnight and 4 AM creating profitable growth, or are they costing
 Zippto money?




      316,981                        16.89%                    -₹21.52                     +₹97.17
                                     NIGHT SHARE SINCE
   CLEAN DELIVERED ORDERS                                    NIGHT MARGIN / ORDER          DAY MARGIN / ORDER
                                          LAUNCH




 Executive summary
 The night service is not profitable under the supplied cost assumptions: it contributes -₹21.52 per night order
 after night-store cost, compared with +₹97.17 per day order. Bengaluru is close to break-even at night;
 Hyderabad and Gurugram are the weakest cities per night order. The free-delivery experiment increased night
 order frequency, but did not show a statistically clear increase in the number of customers who tried night
 delivery, and the free-delivery group generated less night variable contribution per assigned user.

 Recommended direction
 Do not expand blanket free delivery yet. Test targeted pricing or minimum-basket rules, and run controlled
 operating-hour or capacity pilots in Hyderabad and Gurugram. Keep Bengaluru and Mumbai as optimisation
 candidates. Monitor margin, demand, repeat behaviour and delivery quality together. Do not close stores solely
 from this analysis.

 What the analysis includes
 Raw order cleaning, 12 required business questions, hour/city unit economics, customer-level randomized
 experiment analysis, confidence intervals, a week-by-week fading-effect check, an interactive dashboard and a
 one-page CFO recommendation.




ZIPPTO NIGHT OWL | INDIA AI OPEN ROUND 2                                                                           1
<PARSED TEXT FOR PAGE: 2 / 6>
 1. Data quality and cleaning
 The source contains 340,249 raw rows. Cleaning was performed before calculating business results. City and
 timestamp formats were standardised before duplicate IDs were removed, because otherwise the same logical
 order can look different in the raw file.

  Check                      Finding                     Action / interpretation

  Raw rows                   340,249                     Starting point.

  Repeated order IDs         3,702 extra rows            Removed one extra row per order ID after city/time standardisation; 0
                                                         conflicting logical groups.

  Exact raw duplicate rows   1,133                       Only these were exact matches before standardising.

  City spelling/spacing      102,359 rows                Mapped aliases and trimmed spaces to four canonical cities; 0 store-city
                                                         mismatches.

  UTC timestamps             102,224 rows                Converted legacy_pos Z timestamps to IST; app timestamps were already IST.

  Test rows                  917 raw rows / 900 unique   Excluded test orders from business metrics.
                             test orders

  Refund rows                10,005 unique non-test      Linked all to parent orders; 0 unmatched.
                             refunds

  Missing delivery minutes   18,921 raw rows             0 delivered orders had missing delivered_minutes; missing values were on
                                                         non-delivered rows.




 Refund handling
 Refund rows have a negative GMV and an order ID ending in -R. Removing the suffix links each refund to its
 original delivered order. Refunds are assigned to the original order's date, city and night/day cohort, rather than
 the later refund-row timestamp. This matters because the refund row is recorded six hours after its original order
 in this dataset.

 Final row counts
 After deduplication, the file contains 317,851 delivered rows, 10,005 refund rows and 8,691 cancelled rows.
 Excluding 900 unique test orders leaves 316,981 valid delivered orders for analysis.

 Night-store cost coverage
 There are 16 night-enabled stores over 56 nights, or 896 store-nights. All 896 store-nights had orders; zero-order
 store-nights = 0. Total fixed night-store cost = ₹2,060,800.




ZIPPTO NIGHT OWL | INDIA AI OPEN ROUND 2                                                                                              2
<PARSED TEXT FOR PAGE: 3 / 6>
 2. Answers to the 12 business questions
 All answers below use unique, non-test delivered orders. Since-launch means 28 September 2026 onward. Night
 means 00:00-03:59 IST.

  #      Question                                                     Verified answer

  1      Cleaned delivered orders, all 16 weeks                       316981

  2      Net GMV by city since launch                                 See q2_net_gmv_by_city.csv

  3      Night-order share since launch                               16.89%

  4      Night / day AOV                                              ₹475.08 / ₹575.30

  5      Night / day on-time rate                                     80.31% / 66.58%

  6      Night / day contribution margin per order                    -₹21.52 / +₹97.17

  7      Worst city for night margin per order                        Hyderabad: -₹52.14

  8      Night repeat rate                                            85.72%

  9      Night / day refund rate                                      2.72% / 1.81%

  10     Duplicate order rows removed                                 3702

  11     Raw rows with UTC timestamps                                 102224

  12     Night orders per assigned user and lift                      Free 0.7467; Control 0.6501; Lift 14.85%




 Q2. Net GMV by city
  Rank       City                                  Delivered orders               Net GMV

  1          Bengaluru                             58,749                         ₹32,123,771.74

  2          Mumbai                                53,326                         ₹29,164,027.49

  3          Gurugram                              31,009                         ₹17,017,372.66

  4          Hyderabad                             30,642                         ₹16,815,852.52

 Refund rate is based on refund amount linked to each original delivered order. Q6 primary margin follows the exact cost-sheet
 formula. A refund-adjusted sensitivity is reported separately rather than silently changing the instructed formula.

 Refund sensitivity
 Because the question mentions refunds while the cost-sheet net-revenue formula does not explicitly state how to
 reduce goods contribution for refunded GMV, the primary answer follows the provided formula. As a sensitivity,
 applying the 22% goods margin to GMV after refunds changes night/day margins to -₹24.36 / +₹94.88 per order.
 The conclusion remains unchanged: night orders are negative on the listed costs.




ZIPPTO NIGHT OWL | INDIA AI OPEN ROUND 2                                                                                         3
<PARSED TEXT FOR PAGE: 4 / 6>
 3. Unit economics: where the money goes
 The supplied formula is: 22% × (GMV - discount) + delivery fee - rider cost - packaging cost - allocated night-store
 cost. This is contribution after the listed costs, not full company net profit.




 Night margin by city
  City                    Night orders     Orders/store-night      Margin/order        Total contribution

  Hyderabad               5,061            22.59                   ₹-52.14             ₹-263,896

  Gurugram                5,239            23.39                   ₹-50.65             ₹-265,380

  Mumbai                  8,973            40.06                   ₹-9.41              ₹-84,422

  Bengaluru               10,070           44.96                   ₹-1.77              ₹-17,816


 Hyderabad has the lowest per-order margin (-₹52.14); Gurugram is close (-₹50.65). Bengaluru (-₹1.77) and
 Mumbai (-₹9.41) are much closer to break-even. Hyderabad and Gurugram together account for about 84% of the
 total night contribution loss. This is a low-volume utilisation problem, not empty stores: every enabled store-night
 had at least one order.




 Night demand is concentrated early: 12,281 orders at 00:00, 8,796 at 01:00, 5,303 at 02:00 and 2,963 at 03:00.
 About 72% of night orders arrive in the first two hours. This supports testing narrower operating hours, but not
 shutting the later period without a controlled service-level test.




ZIPPTO NIGHT OWL | INDIA AI OPEN ROUND 2                                                                                4
<PARSED TEXT FOR PAGE: 5 / 6>
 4. Experiment: free delivery versus control
 The experiment assigned customers to free_delivery or control. The denominator includes every assigned
 customer, even those who placed zero night orders. This avoids overstating the order rate by looking only at
 buyers.




 Randomisation checks
 Group sizes were 21,098 free-delivery users and 20,902 control users. Pre-launch order frequency was 3.408
 versus 3.414 orders per user (difference -0.0065; 95% CI -0.0648 to +0.0517; p=0.826). Pre-launch GMV per user
 was ₹1,961.78 versus ₹1,972.91 (difference -₹11.13; 95% CI -₹46.19 to +₹23.93; p=0.534). City mix was also
 balanced (chi-square p=0.492). No material imbalance was detected in these checks.

  Measure                           Free delivery   Control          Difference / evidence

  Customers with 1+ night order     21.53%          21.18%           +0.35 percentage points; 95% CI -0.43 to +1.14; p=0.377 (not
                                                                     significant)

  Night orders per assigned user    0.7467          0.6501           +14.85% lift; relative-lift bootstrap 95% CI +10.14% to +19.79%;
                                                                     p<0.001

  Night AOV                         ₹475.54         ₹474.54          +0.99 INR; customer-cluster bootstrap 95% CI -4.25 to +6.31 INR (no
                                                                     clear difference)

  Night variable contribution per   ₹27.82          ₹40.30           ₹-12.48; 95% CI ₹-14.16 to ₹-10.80; p<0.001
  assigned user

  Day orders per assigned user      3.454           3.421            +0.033; 95% CI -0.026 to +0.091; p=0.275 (not significant)



 Interpretation
 Free delivery increased night order frequency, but not the share of people who tried night delivery in a
 statistically clear way. The free-delivery group generated less night variable contribution per assigned customer,
 even before the shared store-rent allocation. AOV did not materially change. Daytime orders per user did not
 show a significant increase.

 Novelty / fading effect
 The free-versus-control night-order rate lift declined from +36.57% in week 9 to almost zero (-0.03%) in week 16.
 Comparing each user's late four-week order count with their early four-week count, the free-minus-control change
 was -0.0477 orders/user (95% CI -0.0637 to -0.0317; p<0.001). This is consistent with a fading response over
 time; it does not prove that novelty is the only cause.

 Statistical note
 Welch two-sample tests were used for customer-level averages; a two-proportion test was used for night conversion; AOV
 uncertainty used a customer-cluster bootstrap. Confidence intervals describe uncertainty under the observed randomized groups.
 Statistical significance does not automatically mean the effect is commercially worthwhile.




ZIPPTO NIGHT OWL | INDIA AI OPEN ROUND 2                                                                                                5
<PARSED TEXT FOR PAGE: 6 / 6>
 5. Bonus insights, recommendation and limitations
 Bonus A. Do night customers also order more during the day?
 Night customers averaged 3.439 day orders per customer, compared with 3.437 among customers with no night
 order. The difference is tiny (95% CI -0.069 to +0.073; p=0.960). We do not find evidence of a daytime-order
 habit uplift in this dataset.

 Bonus B. Four-week demand outlook
 A straight-line fit to the eight post-launch weekly night-order totals gives a rough next-four-week forecast of
 approximately 13,433 orders (about 3,436, 3,384, 3,332 and 3,281 per week). A flat recent-four-week average
 would imply 14,280. Only eight weekly observations are available, so the trend forecast is a planning baseline,
 not a precise prediction or a guaranteed range.

 Bonus C. Ask-the-data chat
 The dashboard includes a small built-in question box for supported questions about margin, city performance,
 night share, AOV, refunds, repeat rate and the free-delivery experiment. It uses explicit calculations on the
 cleaned data and tells users when a question is outside its supported scope; it does not invent a free-form AI
 answer.

 CFO recommendations
 1. Pause blanket free night delivery and test targeted fees or minimum-basket thresholds in a controlled
 experiment. 2. Run focused operating-hour / capacity pilots in Hyderabad and Gurugram, with service-level and
 demand safeguards. 3. Optimise Bengaluru and Mumbai toward break-even rather than applying a
 one-size-fits-all city decision. 4. Continue to monitor night contribution per order, conversion, repeat frequency,
 refunds and on-time delivery together.

 Risks and limitations
 The dataset contains only eight post-launch weeks; long-term demand and treatment effects remain uncertain.
 The margin is contribution using only the supplied cost sheet, not complete accounting profit. Refund-adjusted
 sensitivity is shown separately because the exact treatment of refund rows in the supplied net-revenue formula is
 not fully explicit. The daytime-habit comparison is descriptive, not causal. The forecast has a small training
 window. Store closures or operating-hour changes should be tested with operational coverage and service-level
 data.

 AI judgment / validation
 AI tools helped draft code and explain analysis choices. The calculations were checked independently in Pandas
 and by executing all 14 SQL statements (12 answers plus 2 M2 supporting queries) in SQLite. One AI suggestion
 claimed that Hyderabad and Gurugram had zero-order store-nights and recommended closing stores. The audit
 showed 896/896 store-nights had orders; the correct issue was lower orders per store-night. The recommendation
 was therefore changed to a controlled utilisation pilot, not immediate closure.

 Reproducibility
 Run `python analyze.py`, `python experiment_analysis.py` and `python validate_sql.py`. The dashboard runs with `streamlit run
 app.py`. The SQL in `sql/answers.sql` was executed successfully against the generated tables.




ZIPPTO NIGHT OWL | INDIA AI OPEN ROUND 2                                                                                         6