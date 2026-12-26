# CFO memo — Zippto Night Owl

**Decision: pause blanket free night delivery. Keep the service running while testing targeted pricing and local operating changes.**

## Three pieces of evidence

1. **Night orders are currently contribution-negative.** Since launch, 29,343 orders (16.89% of delivered volume) were placed between 00:00 and 04:00 IST. Contribution after the supplied rider, packaging and enabled-store costs is **−₹21.52 per order**, versus **+₹97.17** during the day.
2. **The problem is concentrated by city, not caused by empty store-nights.** Hyderabad has the weakest night contribution (**−₹52.14/order**), followed by Gurugram (**−₹50.65/order**). Bengaluru is near break-even (**−₹1.77/order**) and Mumbai is at **−₹9.41/order**. All 896 enabled store-nights had orders.
3. **Free delivery buys frequency at the expense of contribution.** The randomized test lifted night orders per assigned user by **14.85%**, but reduced night variable contribution per assigned user by **₹12.48** (95% CI −₹14.16 to −₹10.80; p < 0.001). Night AOV did not materially change: +₹0.99 (95% CI −₹4.21 to +₹6.19; p = 0.708).

## Actions

- Replace blanket free delivery with a controlled test of targeted delivery fees and minimum-basket thresholds. Make contribution per assigned customer the primary outcome; track conversion, repeat and service level as guardrails.
- Run operating-hour, pricing and rider-capacity pilots in Hyderabad and Gurugram before considering closures.
- Optimise Bengaluru and Mumbai toward break-even; do not apply one national policy to all four cities.

## Risks and caveats

Contribution uses only costs in the supplied sheet; it is not full accounting profit. There are eight post-launch weeks, so long-term treatment effects and the four-week demand forecast are uncertain. The fee scenario assumes no demand response and is arithmetic only. The primary margin follows the brief's net-revenue formula; a refund-adjusted sensitivity is also shown in the technical report. No store closures should be based on this analysis alone.

**Prepared from:** Zippto Night Owl dataset v1.1; 340,249 raw rows; 316,981 cleaned delivered orders; all 12 required SQL answers and 2 supporting queries executed in SQLite.