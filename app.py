from __future__ import annotations

import gzip
import io
import json
import lzma
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent
DATA_FILE = ROOT / "outputs" / "dashboard_data.json"

st.set_page_config(page_title="Zippto Night Owl | Unit Economics", page_icon="🌙", layout="wide")


@st.cache_data(show_spinner=False)
def load_data() -> dict:
    compressed = ROOT / "outputs" / "dashboard_data.json.gz"
    if compressed.exists():
        with gzip.open(compressed, "rt", encoding="utf-8") as stream:
            return json.load(stream)
    if not DATA_FILE.exists():
        raise FileNotFoundError("Verified dashboard data is missing. Run the analysis pipeline first.")
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


@st.cache_data(show_spinner=False)
def load_drilldown() -> pd.DataFrame:
    compressed = ROOT / "outputs" / "dashboard_drilldown.csv.xz"
    path = ROOT / "outputs" / "dashboard_drilldown.csv"
    if compressed.exists():
        return pd.read_csv(compressed)
    if not path.exists():
        raise FileNotFoundError("Filterable drill-down data is missing. Run the analysis pipeline first.")
    return pd.read_csv(path)


@st.cache_data(show_spinner=False)
def load_customer_filter_detail() -> pd.DataFrame:
    path = ROOT / "outputs" / "customer_filter_detail.csv.xz"
    if path.exists():
        return pd.read_csv(path)
    # GitHub stores the compressed file as numbered binary parts to keep each
    # upload comfortably below the API payload limit. Join before decompression.
    parts = sorted((ROOT / "outputs" / "customer_filter_detail.parts").glob("part*.bin"))
    if parts:
        compressed = b"".join(part.read_bytes() for part in parts)
        return pd.read_csv(io.BytesIO(lzma.decompress(compressed)), compression=None)
    raise FileNotFoundError("Customer-level repeat-rate data is missing. Run the analysis pipeline first.")


def inr(value: float, decimals: int = 2) -> str:
    return f"₹{value:,.{decimals}f}"


def answer_question(question: str, data: dict) -> str:
    """Grounded response over verified values; declines unsupported questions."""
    q = question.lower()
    m = data["metrics"]
    exp = data["experiment"]
    cities = sorted(data["cities"], key=lambda x: x["night_contribution_per_order"])
    weakest = cities[0]
    if any(k in q for k in ["profit", "margin", "sustainable", "break even", "break-even", "profitable"]):
        gap = max(0, -m["night_contribution_per_order"])
        return (f"Night delivery is currently below break-even on the supplied cost sheet: {inr(m['night_contribution_per_order'])} per order, "
                f"versus {inr(m['day_contribution_per_order'])} during the day. An additional fee of about {inr(gap)} per night order "
                "would close the arithmetic gap only if demand and all other costs stayed unchanged. This is contribution, not full accounting profit.")
    if any(k in q for k in ["city", "hyderabad", "gurugram", "bengaluru", "mumbai", "where"]):
        return (f"{weakest['city']} has the weakest night contribution at {inr(weakest['night_contribution_per_order'])} per order "
                f"across {weakest['night_orders']:,} night orders. Gurugram is next at {inr(cities[1]['night_contribution_per_order'])}. "
                "All 896 enabled store-nights had at least one order, so the evidence points to low utilisation rather than empty store-nights.")
    if any(k in q for k in ["experiment", "free delivery", "free-delivery", "control", "lift"]):
        groups = {x["experiment_group"]: x for x in exp["groups"]}
        f, c = groups["free_delivery"], groups["control"]
        test = exp["tests"]["night_variable_contribution_per_user"]
        return (f"Free delivery increased night orders per assigned user from {c['night_orders_per_user']:.4f} to "
                f"{f['night_orders_per_user']:.4f} ({exp['lift_pct']:.2f}% lift). However, night variable contribution per assigned user "
                f"fell by {inr(test['difference'])} (95% CI {inr(test['ci95_low'])} to {inr(test['ci95_high'])}). "
                "More orders did not translate into better contribution; do not expand blanket free delivery based on order lift alone.")
    if any(k in q for k in ["refund", "refunds", "return"]):
        return (f"Refunded GMV is {m['night_refund_rate_pct']:.2f}% of night GMV versus {m['day_refund_rate_pct']:.2f}% by day. "
                "Refunds are linked to the original delivered order and assigned to that order's city and night/day cohort.")
    if any(k in q for k in ["repeat", "retention", "loyal"]):
        return f"The night repeat rate is {m['night_repeat_rate_pct']:.2f}%: customers with at least one night order since launch who placed two or more night orders."
    if any(k in q for k in ["on time", "on-time", "delivery quality", "late"]):
        return (f"On-time delivery is {m['night_on_time_pct']:.2f}% at night and {m['day_on_time_pct']:.2f}% by day, "
                "using delivered minutes less than or equal to promised minutes.")
    if any(k in q for k in ["average order", "aov", "basket", "order value"]):
        aov = exp["tests"]["night_aov"]
        return (f"Average night order value is {inr(aov['free_aov'])} for free delivery and {inr(aov['control_aov'])} for control. "
                f"The difference is {inr(aov['difference'])} (customer-clustered 95% CI {inr(aov['ci95_low'])} to {inr(aov['ci95_high'])}; "
                f"p = {aov['p_value']:.3f}), so the experiment does not show a clear AOV change. Overall night/day AOV is {inr(m['night_aov'])} / {inr(m['day_aov'])}.")
    if any(k in q for k in ["share", "volume", "orders", "night orders"]):
        return (f"There are {m['night_orders']:,} night orders out of {m['since_launch_delivered_orders']:,} since-launch delivered orders, "
                f"or {m['night_share_pct']:.2f}%. Night is defined as 00:00–03:59 IST.")
    if any(k in q for k in ["duplicate", "utc", "timestamp", "clean"]):
        dq = data["data_quality"]
        return (f"The raw file has {dq['duplicate_rows_removed']:,} extra order rows removed after normalising IDs and dimensions, "
                f"and {dq['utc_rows']:,} timestamps explicitly stamped UTC. UTC timestamps were converted to IST; unmarked app timestamps were treated as IST.")
    return ("I can answer questions about night/day profitability, city margins, free-delivery experiment results, refunds, repeat rate, "
            "on-time delivery, AOV, night share, and data cleaning. Try one of those topics so I can answer from the verified dataset.")


try:
    data = load_data()
    drilldown = load_drilldown()
    customer_detail = load_customer_filter_detail()
except Exception as exc:
    st.error(str(exc))
    st.code("python analyze.py --input /path/to/zippto_night_owl_v1.1.zip\nstreamlit run app.py")
    st.stop()

m = data["metrics"]
exp = data["experiment"]

with st.sidebar:
    st.title("Explore filters")
    st.caption("Filter the since-launch order table; the detail view updates from these selections.")
    city_options = sorted(drilldown["city_clean"].dropna().unique().tolist())
    selected_cities = st.multiselect("City", city_options, default=city_options)
    selected_band = st.selectbox("Hour band", ["All", "Night", "Day"], index=0)
    week_options = sorted(drilldown["launch_week"].dropna().astype(int).unique().tolist())
    selected_weeks = st.multiselect("Launch week", week_options, default=week_options)
    group_options = sorted(drilldown["experiment_group"].dropna().unique().tolist())
    selected_groups = st.multiselect("Experiment group", group_options, default=group_options)

filtered = drilldown[
    drilldown["city_clean"].isin(selected_cities)
    & drilldown["launch_week"].isin(selected_weeks)
    & drilldown["experiment_group"].isin(selected_groups)
]
filtered_customers = customer_detail[
    customer_detail["city_clean"].isin(selected_cities)
    & customer_detail["launch_week"].isin(selected_weeks)
    & customer_detail["experiment_group"].isin(selected_groups)
]
if selected_band != "All":
    filtered = filtered[filtered["hour_band"] == selected_band]
    filtered_customers = filtered_customers[filtered_customers["hour_band"] == selected_band]

st.title("🌙 Zippto Night Owl")
st.caption("India AI Open · Data Analyst (Gen AI) · Decision dashboard · Data period: 3 Aug–22 Nov 2026")

with st.container(border=True):
    st.markdown("**Executive readout**")
    st.write(
        f"Night delivery generated **{m['night_orders']:,} orders ({m['night_share_pct']:.2f}% of since-launch volume)**, "
        f"but its contribution was **{inr(m['night_contribution_per_order'])} per order**, versus "
        f"**{inr(m['day_contribution_per_order'])}** during the day. Free delivery lifted night order frequency by "
        f"**{exp['lift_pct']:.2f}%**, while reducing variable contribution per assigned user."
    )

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Clean delivered orders", f"{m['clean_delivered_orders']:,}")
k2.metric("Night orders", f"{m['night_orders']:,}")
k3.metric("Night share", f"{m['night_share_pct']:.2f}%")
k4.metric("Night contribution / order", inr(m["night_contribution_per_order"]), delta=inr(m["night_contribution_per_order"] - m["day_contribution_per_order"]))
k5.metric("Night repeat rate", f"{m['night_repeat_rate_pct']:.2f}%")

overview, city_tab, experiment_tab, explore_tab, methods = st.tabs(["Overview", "City economics", "Experiment", "Explore & drill down", "Method & validation"])

with overview:
    left, right = st.columns([1.2, 1])
    with left:
        st.subheader("Night orders by hour (IST)")
        hourly = pd.DataFrame(data["night_by_hour"])
        fig = px.bar(hourly, x="hour", y="orders", text="orders", labels={"hour": "Hour of day", "orders": "Night orders"})
        fig.update_layout(xaxis=dict(tickmode="array", tickvals=[0, 1, 2, 3]), margin=dict(l=10, r=10, t=25, b=10), height=340)
        fig.update_traces(texttemplate="%{text:,}", textposition="outside")
        st.plotly_chart(fig, use_container_width=True)
    with right:
        st.subheader("Day versus night")
        comparison = pd.DataFrame([
            {"Metric": "Average order value", "Night": inr(m["night_aov"]), "Day": inr(m["day_aov"])},
            {"Metric": "On-time delivery", "Night": f"{m['night_on_time_pct']:.2f}%", "Day": f"{m['day_on_time_pct']:.2f}%"},
            {"Metric": "Contribution / order", "Night": inr(m["night_contribution_per_order"]), "Day": inr(m["day_contribution_per_order"])},
            {"Metric": "Refund rate", "Night": f"{m['night_refund_rate_pct']:.2f}%", "Day": f"{m['day_refund_rate_pct']:.2f}%"},
        ])
        st.dataframe(comparison, hide_index=True, use_container_width=True)
        st.info("Night on-time performance is higher than day, but night contribution remains negative after the supplied fixed store cost.")

    st.subheader("CFO break-even scenario")
    fee = st.slider("Additional fee per night order (₹)", min_value=0, max_value=100, value=25, step=1)
    scenario_cm = m["night_contribution_per_order"] + fee
    a, b, c = st.columns(3)
    a.metric("Current night contribution", inr(m["night_contribution_per_order"]))
    b.metric("Scenario contribution", inr(scenario_cm), delta=inr(fee))
    c.metric("Arithmetic break-even fee", inr(max(0, -m["night_contribution_per_order"])))
    st.caption("Illustrative only: assumes every rupee of additional fee is retained and demand, discounts, rider cost and operating mix do not change. Test customer response before acting.")

with city_tab:
    st.subheader("Night contribution by city")
    city = pd.DataFrame(data["cities"]).sort_values("night_contribution_per_order")
    fig = px.bar(city, x="city", y="night_contribution_per_order", text="night_contribution_per_order", labels={"city": "City", "night_contribution_per_order": "Contribution per night order (₹)"})
    fig.add_hline(y=0, line_dash="dash", line_color="gray")
    fig.update_traces(texttemplate="₹%{text:.2f}", textposition="outside")
    fig.update_layout(height=380, margin=dict(l=10, r=10, t=20, b=10))
    st.plotly_chart(fig, use_container_width=True)
    st.subheader("Net GMV by city since launch")
    gmv = city.sort_values("net_gmv", ascending=False)
    fig2 = px.bar(gmv, x="city", y="net_gmv", text="net_gmv", labels={"city": "City", "net_gmv": "Net GMV (₹)"})
    fig2.update_traces(texttemplate="₹%{text:,.0f}", textposition="outside")
    fig2.update_layout(height=350, margin=dict(l=10, r=10, t=20, b=10))
    st.plotly_chart(fig2, use_container_width=True)
    display_city = city[["city", "delivered_orders", "net_gmv", "night_orders", "night_fixed_cost", "night_contribution_per_order"]].copy()
    display_city.columns = ["City", "Delivered orders", "Net GMV (₹)", "Night orders", "Night fixed cost (₹)", "Night contribution / order (₹)"]
    st.dataframe(display_city.style.format({"Net GMV (₹)": "₹{:,.2f}", "Night fixed cost (₹)": "₹{:,.0f}", "Night contribution / order (₹)": "₹{:.2f}"}), hide_index=True, use_container_width=True)
    st.caption("The weakest city is Hyderabad at −₹52.14 per night order, narrowly followed by Gurugram at −₹50.65. Every enabled store-night had orders (896 of 896); do not infer that stores were empty.")

with experiment_tab:
    st.subheader("Free delivery increased order frequency, not contribution")
    groups = {x["experiment_group"]: x for x in exp["groups"]}
    free = groups["free_delivery"]
    control = groups["control"]
    e1, e2, e3 = st.columns(3)
    e1.metric("Night orders / assigned user · free", f"{free['night_orders_per_user']:.4f}")
    e2.metric("Night orders / assigned user · control", f"{control['night_orders_per_user']:.4f}")
    e3.metric("Relative lift", f"+{exp['lift_pct']:.2f}%")
    exp_table = pd.DataFrame([
        {"Group": "Free delivery", "Assigned users": free["assigned_users"], "Night orders": free["night_orders"], "Night orders / user": free["night_orders_per_user"], "Night variable contribution / user (₹)": free["night_variable_contribution_per_user"]},
        {"Group": "Control", "Assigned users": control["assigned_users"], "Night orders": control["night_orders"], "Night orders / user": control["night_orders_per_user"], "Night variable contribution / user (₹)": control["night_variable_contribution_per_user"]},
    ])
    st.dataframe(exp_table.style.format({"Night orders / user": "{:.4f}", "Night variable contribution / user (₹)": "₹{:.2f}"}), hide_index=True, use_container_width=True)
    tests = exp["tests"]
    cm_test = tests["night_variable_contribution_per_user"]
    st.warning(
        f"Free delivery lowered night variable contribution per assigned user by {inr(cm_test['difference'])} "
        f"(95% CI {inr(cm_test['ci95_low'])} to {inr(cm_test['ci95_high'])}; p < 0.001). "
        "This excludes the shared night-store fixed cost, so it is not the full programme contribution."
    )
    aov_test = tests["night_aov"]
    conv_test = tests["night_conversion"]
    st.markdown(
        f"**AOV:** {inr(aov_test['free_aov'])} free vs {inr(aov_test['control_aov'])} control; "
        f"difference {inr(aov_test['difference'])}, 95% CI {inr(aov_test['ci95_low'])} to {inr(aov_test['ci95_high'])}, p = {aov_test['p_value']:.3f}. "
        f"**Conversion:** {conv_test['free_rate_pct']:.2f}% vs {conv_test['control_rate_pct']:.2f}%; "
        f"difference {conv_test['difference_percentage_points']:.2f} pp, 95% CI {conv_test['ci95_percentage_points'][0]:.2f} to {conv_test['ci95_percentage_points'][1]:.2f} pp, p = {conv_test['p_value']:.3f}."
    )
    baseline_orders = tests["prelaunch_orders_per_user"]
    baseline_gmv = tests["prelaunch_gmv_per_user"]
    city_p = tests["city_mix"]["p_value"]
    st.caption(f"Randomisation checks: pre-launch orders/user difference {baseline_orders['difference']:.4f} (p = {baseline_orders['p_value']:.3f}); pre-launch GMV/user difference {inr(baseline_gmv['difference'])} (p = {baseline_gmv['p_value']:.3f}); city mix chi-square p = {city_p:.3f}.")
    st.subheader("Weekly night orders per assigned user")
    weekly = pd.DataFrame(exp["weekly_per_user"])
    weekly_long = weekly.melt(id_vars="launch_week", value_vars=["free_delivery", "control"], var_name="Group", value_name="Night orders per assigned user")
    fig3 = px.line(weekly_long, x="launch_week", y="Night orders per assigned user", color="Group", markers=True)
    fig3.update_layout(xaxis_title="Week since launch", height=350, margin=dict(l=10, r=10, t=20, b=10))
    st.plotly_chart(fig3, use_container_width=True)
    st.caption("The treatment group's weekly order rate converges toward control by week 8. This is consistent with a fading response, but does not prove novelty is the only cause.")

with explore_tab:
    st.subheader("Filtered operating view")
    if filtered.empty:
        st.warning("No rows match the selected filters. Change one or more filters in the sidebar.")
    else:
        orders_n = int(filtered["order_count"].sum())
        gross = float(filtered["gross_gmv"].sum())
        refunds = float(filtered["refund_gmv"].sum())
        contrib = float(filtered["contribution_total"].sum())
        on_time = float(filtered["on_time_orders"].sum() / orders_n * 100)
        customer_orders = filtered_customers.groupby("customer_id", as_index=False)["order_count"].sum()
        repeat_rate = float((customer_orders["order_count"] >= 2).mean() * 100) if not customer_orders.empty else 0.0
        f1, f2, f3, f4, f5, f6 = st.columns(6)
        f1.metric("Filtered orders", f"{orders_n:,}")
        f2.metric("Gross GMV", inr(gross, 0))
        f3.metric("AOV", inr(gross / orders_n))
        f4.metric("Contribution / order", inr(contrib / orders_n))
        f5.metric("Repeat rate", f"{repeat_rate:.2f}%")
        f6.metric("On-time", f"{on_time:.2f}%")
        e_left, e_right = st.columns(2)
        with e_left:
            by_hour = filtered.groupby(["hour", "experiment_group"], as_index=False)["order_count"].sum()
            fig = px.bar(by_hour, x="hour", y="order_count", color="experiment_group", barmode="group", labels={"hour": "Hour (IST)", "order_count": "Orders", "experiment_group": "Experiment group"})
            fig.update_layout(height=330, margin=dict(l=10, r=10, t=20, b=10))
            st.plotly_chart(fig, use_container_width=True)
        with e_right:
            by_city = filtered.groupby("city_clean", as_index=False).agg(orders=("order_count", "sum"), contribution=("contribution_total", "sum"))
            by_city["contribution_per_order"] = by_city["contribution"] / by_city["orders"]
            fig = px.bar(by_city, x="city_clean", y="contribution_per_order", text="contribution_per_order", labels={"city_clean": "City", "contribution_per_order": "Contribution / order (₹)"})
            fig.add_hline(y=0, line_dash="dash", line_color="gray")
            fig.update_traces(texttemplate="₹%{text:.2f}", textposition="outside")
            fig.update_layout(height=330, margin=dict(l=10, r=10, t=20, b=10))
            st.plotly_chart(fig, use_container_width=True)
        st.subheader("Drill-down: city × hour × launch week × experiment group")
        drill_cols = ["city_clean", "hour_band", "hour", "launch_week", "experiment_group", "order_count", "unique_customers", "gross_gmv", "refund_gmv", "average_order_value", "contribution_per_order", "on_time_pct"]
        st.dataframe(filtered[drill_cols].sort_values(["city_clean", "launch_week", "hour", "experiment_group"]), hide_index=True, use_container_width=True)
        st.caption(f"Filtered refunds are {refund / gross * 100:.2f}% of GMV. Repeat rate is customers with 2+ orders divided by customers with 1+ order in the selected filter. Filtered contribution allocates store-night cost to orders; the headline Q6 answer uses the full fixed-cost ledger, including any zero-order store-nights.")
        st.download_button("Download filtered detail (CSV)", filtered.to_csv(index=False).encode("utf-8"), file_name="zippto_filtered_drilldown.csv", mime="text/csv")

with methods:
    st.subheader("Definitions and cleaning")
    st.markdown("- **Night:** 00:00–03:59 IST. **Since launch:** 28 September 2026 onward.\n- Only unique, non-test `DELIVERED` orders are used for order metrics.\n- Store city is the authoritative city dimension; order city spellings are checked against it.\n- UTC-stamped legacy timestamps are converted to IST. Naive app timestamps are interpreted as IST. Parsing uses mixed formats to avoid silently dropping rows.\n- Refund rows ending in `-R` are linked to the original order and allocated to the original order's city and night/day cohort.\n- Contribution follows the supplied formula: 22% × (GMV − discount) + delivery fee − rider cost − packaging − night store costs.")
    quality = pd.DataFrame([
        {"Check": "Raw order rows", "Result": data["data_quality"]["raw_order_rows"]},
        {"Check": "Duplicate extra rows removed", "Result": data["data_quality"]["duplicate_rows_removed"]},
        {"Check": "Exact raw duplicates", "Result": data["data_quality"]["exact_raw_duplicate_rows"]},
        {"Check": "Rows with non-canonical city labels", "Result": data["data_quality"]["city_alias_rows"]},
        {"Check": "Raw UTC-stamped rows", "Result": data["data_quality"]["utc_rows"]},
        {"Check": "Raw / unique test rows", "Result": f"{data['data_quality']['raw_test_rows']} / {data['data_quality']['unique_test_rows']}"},
        {"Check": "Linked refund rows", "Result": data["data_quality"]["refund_rows_linked"]},
        {"Check": "Unmatched refund rows", "Result": data["data_quality"]["unmatched_refunds"]},
        {"Check": "Night-enabled store-nights", "Result": m["store_nights"]},
        {"Check": "Zero-order store-nights", "Result": m["zero_order_store_nights"]},
        {"Check": "Total night-store fixed cost (₹)", "Result": m["night_fixed_cost_total"]},
    ])
    st.dataframe(quality, hide_index=True, use_container_width=True)
    st.subheader("Refund sensitivity")
    st.write(
        f"The mandated cost-sheet formula produces night/day contribution of {inr(m['night_contribution_per_order'])} / "
        f"{inr(m['day_contribution_per_order'])}. If the 22% goods margin is additionally reduced by linked refund GMV, "
        f"the sensitivity becomes {inr(m['refund_adjusted_night_contribution_per_order_sensitivity'])} / "
        f"{inr(m['refund_adjusted_day_contribution_per_order_sensitivity'])}. This is shown separately because the supplied net-revenue formula does not explicitly include a refund adjustment."
    )
    st.subheader("SQL and reproducibility")
    st.write("The pipeline creates a SQLite database and executes all 12 required answers plus 2 supporting queries. SQL source: `sql/answers.sql`. Outputs and full methodology are in `docs/`.")

st.divider()
with st.expander("Bonus analysis: daytime habit and four-week night-demand outlook"):
    habit = exp["tests"]["daytime_orders_by_night_customer"]
    forecast = exp["four_week_demand_forecast"]
    st.write(f"Assigned customers with at least one night order averaged {habit['treated_mean']:.3f} day orders, versus {habit['control_mean']:.3f} among customers with no night order. Difference {habit['difference']:.3f} (95% CI {habit['ci95_low']:.3f} to {habit['ci95_high']:.3f}; p = {habit['p_value']:.3f}); no measurable daytime-habit uplift in this comparison.")
    st.write(f"A straight-line fit to eight weekly night-order totals gives a four-week planning baseline of **{forecast['four_week_total']:,}** orders ({', '.join(str(x['orders']) for x in forecast['forecast'])} by week). The recent-four-week average would imply {forecast['recent_four_week_average_total']:,}. This short-history forecast is descriptive, not a reliable long-term prediction.")

st.divider()
st.subheader("Ask the analysis")
st.caption("Grounded responses are generated from the verified analysis outputs. Unsupported questions are not guessed.")
question = st.text_input("Ask about profit, city performance, the experiment, refunds, repeat rate, delivery quality or cleaning", placeholder="Why is night delivery losing money?")
if st.button("Get answer", type="primary", disabled=not question.strip()):
    st.write(answer_question(question, data))

st.caption("Source: India AI Open Round 2 dataset v1.1. Contribution is based only on costs supplied in the brief and is not full accounting profit.")