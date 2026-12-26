import gzip
import io
import json
import lzma
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUTPUTS = ROOT / "outputs"


def data():
    compressed = OUTPUTS / "dashboard_data.json.gz"
    if compressed.exists():
        with gzip.open(compressed, "rt", encoding="utf-8") as stream:
            return json.load(stream)
    return json.loads((OUTPUTS / "dashboard_data.json").read_text(encoding="utf-8"))


def customer_filter_detail():
    compressed = OUTPUTS / "customer_filter_detail.csv.xz"
    if compressed.exists():
        return pd.read_csv(compressed)
    parts = sorted((OUTPUTS / "customer_filter_detail.parts").glob("part*.bin"))
    if parts:
        payload = b"".join(part.read_bytes() for part in parts)
        return pd.read_csv(io.BytesIO(lzma.decompress(payload)))
    raise FileNotFoundError("customer filter detail is missing")


def test_core_business_results_match_verified_dataset():
    payload = data()
    m = payload["metrics"]
    assert m["clean_delivered_orders"] == 316_981
    assert m["since_launch_delivered_orders"] == 173_726
    assert m["night_orders"] == 29_343
    assert round(m["night_share_pct"], 2) == 16.89
    assert round(m["night_contribution_per_order"], 2) == -21.52
    assert round(m["day_contribution_per_order"], 2) == 97.17
    assert round(m["night_repeat_rate_pct"], 2) == 85.72


def test_city_ranking_and_full_store_night_cost_ledger():
    payload = data()
    cities = {row["city"]: row for row in payload["cities"]}
    assert round(cities["Hyderabad"]["night_contribution_per_order"], 2) == -52.14
    assert round(cities["Gurugram"]["night_contribution_per_order"], 2) == -50.65
    assert payload["metrics"]["store_nights"] == 896
    assert payload["metrics"]["zero_order_store_nights"] == 0
    assert payload["metrics"]["night_fixed_cost_total"] == 2_060_800


def test_experiment_includes_all_assigned_users():
    payload = data()
    groups = {x["experiment_group"]: x for x in payload["experiment"]["groups"]}
    assert groups["free_delivery"]["assigned_users"] == 21_098
    assert groups["control"]["assigned_users"] == 20_902
    assert groups["free_delivery"]["night_orders"] == 15_754
    assert groups["control"]["night_orders"] == 13_589
    assert round(payload["experiment"]["lift_pct"], 2) == 14.85
    assert round(payload["experiment"]["tests"]["night_variable_contribution_per_user"]["difference"], 2) == -12.48


def test_all_fourteen_sql_statements_were_executed():
    payload = data()
    assert set(payload["sql_results"]) == {*(f"Q{i}" for i in range(1, 13)), "M1", "M2"}
    assert len(payload["sql_results"]) == 14
    assert payload["sql_results"]["Q10"][0]["duplicate_order_rows_removed"] == 3_702
    assert payload["sql_results"]["Q11"][0]["raw_utc_rows"] == 102_224


def test_data_quality_audit_is_clean():
    dq = data()["data_quality"]
    assert dq["conflicting_duplicate_groups"] == 0
    assert dq["unmatched_refunds"] == 0
    assert dq["delivered_missing_minutes"] == 0
    assert dq["duplicate_rows_removed"] == 3_702


def test_answer_and_documentation_artifacts_exist():
    for rel in [
        "outputs/answer_table.csv",
        "outputs/q2_net_gmv_by_city.csv",
        "outputs/city_night_margin.csv",
        "outputs/experiment_results.csv",
        "outputs/data_quality.csv",
        "outputs/dashboard_drilldown.csv.xz",
        "outputs/dashboard_data.json.gz",
        "outputs/hour_unit_economics.csv",
        "outputs/city_hour_unit_economics.csv",
        "docs/answers.md",
        "docs/Technical_Report.md",
        "docs/CFO_OnePager.md",
        "docs/submission_text.md",
        "sql/answers.sql",
    ]:
        assert (ROOT / rel).is_file(), rel
    assert (OUTPUTS / "customer_filter_detail.csv.xz").is_file() or list((OUTPUTS / "customer_filter_detail.parts").glob("part*.bin"))
    answer_table = pd.read_csv(OUTPUTS / "answer_table.csv")
    assert answer_table.shape[0] == 12


def test_dashboard_filter_detail_covers_since_launch_orders():
    drill = pd.read_csv(OUTPUTS / "dashboard_drilldown.csv.xz")
    customers = customer_filter_detail()
    assert int(drill["order_count"].sum()) == 173_726
    assert int(customers["order_count"].sum()) == 173_726
    assert set(drill["hour_band"].unique()) == {"Day", "Night"}
    assert set(drill["experiment_group"].unique()) >= {"free_delivery", "control"}
    assert drill["launch_week"].nunique() == 8


def test_repeat_rate_filter_data_reproduces_q8_for_night_all_users():
    details = customer_filter_detail()
    night = details.loc[details["hour_band"] == "Night"]
    per_customer = night.groupby("customer_id")["order_count"].sum()
    repeat_rate = (per_customer >= 2).mean() * 100
    assert round(repeat_rate, 2) == 85.72