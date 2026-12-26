#!/usr/bin/env python3
"""Reproducible Zippto Night Owl analysis pipeline.

Usage:
    python analyze.py --input /path/to/zippto_night_owl_v1.1.zip
    python analyze.py --input /path/to/extracted_dataset_directory

The script creates outputs/dashboard_data.json, CSV answer tables and a local
SQLite database containing the tables queried by sql/answers.sql.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import re
import shutil
import sqlite3
import tempfile
import zipfile
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

LAUNCH_DATE = pd.Timestamp("2026-09-28")
REQUIRED_FILES = {
    "orders.csv", "customers.csv", "stores.csv", "riders.csv",
    "experiment_assignment.csv", "cost_sheet.json", "cost_rider_by_hour.csv",
}
CITY_ALIASES = {
    "bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
    "mumbai": "Mumbai", "bombay": "Mumbai",
    "gurugram": "Gurugram", "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad", "hyd": "Hyderabad",
}


def _read_dataset(source: Path):
    """Load input files from a ZIP or directory; safely extract only named files."""
    source = source.expanduser().resolve()
    if source.is_dir():
        root = source
        missing = [name for name in REQUIRED_FILES if not (root / name).exists()]
        if missing:
            raise FileNotFoundError(f"Missing required dataset files: {', '.join(sorted(missing))}")
        return root, None
    if not source.is_file() or source.suffix.lower() != ".zip":
        raise FileNotFoundError(f"Input must be a dataset ZIP or extracted directory: {source}")
    temp = tempfile.TemporaryDirectory(prefix="zippto_dataset_")
    root = Path(temp.name)
    with zipfile.ZipFile(source) as zf:
        available = {Path(name).name: name for name in zf.namelist() if not name.endswith("/")}
        missing = [name for name in REQUIRED_FILES if name not in available]
        if missing:
            temp.cleanup()
            raise FileNotFoundError(f"ZIP is missing required files: {', '.join(sorted(missing))}")
        for name in REQUIRED_FILES:
            (root / name).write_bytes(zf.read(available[name]))
    return root, temp


def _bool_series(series: pd.Series) -> pd.Series:
    if series.dtype == bool:
        return series
    return series.astype(str).str.strip().str.lower().isin({"true", "1", "yes", "y"})


def _welch_summary(treated: pd.Series, control: pd.Series) -> dict[str, float]:
    x = treated.astype(float).to_numpy()
    y = control.astype(float).to_numpy()
    vx, vy = x.var(ddof=1), y.var(ddof=1)
    diff = float(x.mean() - y.mean())
    se = float(np.sqrt(vx / len(x) + vy / len(y)))
    df = float((vx / len(x) + vy / len(y)) ** 2 / ((vx / len(x)) ** 2 / (len(x) - 1) + (vy / len(y)) ** 2 / (len(y) - 1)))
    t_value = diff / se if se else 0.0
    p_value = float(2 * stats.t.sf(abs(t_value), df))
    critical = float(stats.t.ppf(0.975, df))
    return {
        "treated_mean": float(x.mean()), "control_mean": float(y.mean()),
        "difference": diff, "ci95_low": diff - critical * se,
        "ci95_high": diff + critical * se, "p_value": p_value,
    }


def _json_safe(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {str(k): _json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_json_safe(v) for v in obj]
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        return float(obj)
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if pd.isna(obj):
        return None
    return obj


def run_analysis(input_path: Path, output_dir: Path, sql_path: Path) -> dict[str, Any]:
    root, temp = _read_dataset(input_path)
    output_dir.mkdir(parents=True, exist_ok=True)
    try:
        orders = pd.read_csv(root / "orders.csv")
        customers = pd.read_csv(root / "customers.csv")
        stores = pd.read_csv(root / "stores.csv")
        riders = pd.read_csv(root / "riders.csv")
        assignments = pd.read_csv(root / "experiment_assignment.csv")
        costs = json.loads((root / "cost_sheet.json").read_text(encoding="utf-8"))
        rider_rates = pd.read_csv(root / "cost_rider_by_hour.csv")

        raw_rows = len(orders)
        orders["is_test"] = _bool_series(orders["is_test"])
        orders["is_utc"] = orders["created_at"].astype(str).str.endswith("Z")
        # format='mixed' is essential: app timestamps are naive IST, while
        # legacy_pos timestamps use a trailing Z and must be shifted to IST.
        parsed = pd.to_datetime(orders["created_at"].astype(str).str.replace(r"Z$", "", regex=True), format="mixed", errors="raise")
        orders["created_at_ist"] = parsed + pd.to_timedelta(orders["is_utc"].astype(int) * 330, unit="m")
        orders["order_date"] = orders["created_at_ist"].dt.strftime("%Y-%m-%d")
        orders["hour"] = orders["created_at_ist"].dt.hour.astype(int)

        stores["night_enabled"] = _bool_series(stores["night_enabled"])
        store_city = stores.set_index("store_id")["city"].to_dict()
        orders["city_clean"] = orders["store_id"].map(store_city)
        if orders["city_clean"].isna().any():
            raise ValueError("Some order rows have store IDs missing from stores.csv")
        # Verify order-city aliases agree with the authoritative store dimension.
        mapped_order_city = orders["city"].astype(str).str.strip().str.lower().map(CITY_ALIASES)
        city_mismatch = int((mapped_order_city.notna() & mapped_order_city.ne(orders["city_clean"])).sum())
        if city_mismatch:
            raise ValueError(f"Found {city_mismatch} order/store city mismatches after alias normalization")

        duplicated_mask = orders.duplicated("order_id", keep="first")
        duplicate_rows_removed = int(duplicated_mask.sum())
        duplicate_groups = orders.loc[orders["order_id"].duplicated(keep=False)].groupby("order_id")
        comparison_fields = ["customer_id", "store_id", "rider_id", "city_clean", "created_at_ist", "status", "gmv", "discount", "delivery_fee", "promised_minutes", "delivered_minutes", "is_test"]
        conflicting_duplicate_groups = int(duplicate_groups[comparison_fields].nunique(dropna=False).gt(1).any(axis=1).sum()) if duplicate_rows_removed else 0
        if conflicting_duplicate_groups:
            raise ValueError(f"Found {conflicting_duplicate_groups} conflicting duplicate order IDs; inspect before deduplication")

        audit = orders[["order_id", "created_at", "is_utc"]].copy()
        audit["is_duplicate"] = duplicated_mask.astype(int)
        audit["is_test"] = orders["is_test"].astype(int)
        deduped = orders.loc[~duplicated_mask].copy()
        delivered = deduped.loc[(deduped["status"] == "DELIVERED") & (~deduped["is_test"])].copy()
        refunded = deduped.loc[(deduped["status"] == "REFUNDED") & (~deduped["is_test"])].copy()
        refunded["original_order_id"] = refunded["order_id"].astype(str).str.replace(r"-R$", "", regex=True)
        refunded["refund_gmv"] = refunded["gmv"].abs()
        refund_by_order = refunded.groupby("original_order_id")["refund_gmv"].sum()
        delivered["refund_gmv"] = delivered["order_id"].map(refund_by_order).fillna(0.0)
        unmatched_refunds = int((~refunded["original_order_id"].isin(delivered["order_id"])).sum())
        if unmatched_refunds:
            raise ValueError(f"Found {unmatched_refunds} refunds without a matching delivered order")
        delivered["net_gmv"] = delivered["gmv"] - delivered["refund_gmv"]

        launch_mask = delivered["created_at_ist"].ge(LAUNCH_DATE)
        since_launch_end = delivered.loc[launch_mask, "created_at_ist"].max().normalize()
        if pd.isna(since_launch_end):
            raise ValueError("No delivered orders exist since launch date")
        calendar_nights = pd.date_range(LAUNCH_DATE, since_launch_end, freq="D")
        delivered["since_launch"] = launch_mask.astype(int)
        delivered["is_night"] = delivered["hour"].between(0, 3).astype(int)
        delivered["rider_cost"] = delivered["hour"].map(rider_rates.set_index("hour")["rider_cost_per_order"])
        if delivered["rider_cost"].isna().any():
            raise ValueError("Missing rider rate for one or more delivery hours")
        delivered["net_revenue_as_spec"] = costs["gross_margin_on_goods"] * (delivered["gmv"] - delivered["discount"]) + delivered["delivery_fee"]
        delivered["packaging_cost"] = float(costs["packaging_cost_per_order"])
        delivered["variable_cm"] = delivered["net_revenue_as_spec"] - delivered["rider_cost"] - delivered["packaging_cost"]

        since_launch_orders = delivered.loc[delivered["since_launch"] == 1].copy()
        night_orders = since_launch_orders.loc[since_launch_orders["is_night"] == 1].copy()
        enabled_stores = stores.loc[stores["night_enabled"]].copy()
        if len(enabled_stores) == 0:
            raise ValueError("No night-enabled stores in stores.csv")
        store_night_index = pd.MultiIndex.from_product(
            [enabled_stores["store_id"].tolist(), calendar_nights.strftime("%Y-%m-%d").tolist()],
            names=["store_id", "night_date"],
        ).to_frame(index=False)
        store_night_index = store_night_index.merge(enabled_stores[["store_id", "city"]].rename(columns={"city": "city_clean"}), on="store_id", how="left")
        store_night_counts = night_orders.groupby(["store_id", "order_date"]).size().rename("night_orders").reset_index().rename(columns={"order_date": "night_date"})
        store_night_costs = store_night_index.merge(store_night_counts, on=["store_id", "night_date"], how="left")
        store_night_costs["night_orders"] = store_night_costs["night_orders"].fillna(0).astype(int)
        store_night_costs["fixed_cost"] = float(costs["night_store_cost_per_store_per_night_inr"])
        store_night_costs["allocated_cost_per_order"] = np.where(store_night_costs["night_orders"] > 0, store_night_costs["fixed_cost"] / store_night_costs["night_orders"], 0.0)
        if (night_orders["store_id"].isin(enabled_stores["store_id"]) == False).any():
            raise ValueError("Night orders found at stores not marked night-enabled")
        alloc_map = store_night_costs.set_index(["store_id", "night_date"])["allocated_cost_per_order"]
        delivered["store_cost_alloc"] = 0.0
        launched_night_mask = delivered["since_launch"].eq(1) & delivered["is_night"].eq(1)
        delivered.loc[launched_night_mask, "store_cost_alloc"] = [
            float(alloc_map.loc[(sid, dt)]) for sid, dt in zip(delivered.loc[launched_night_mask, "store_id"], delivered.loc[launched_night_mask, "order_date"])
        ]
        delivered["cm_after_store_as_spec"] = delivered["variable_cm"] - delivered["store_cost_alloc"]
        # Refresh cohort subsets after adding per-order store-cost allocation.
        since_launch_orders = delivered.loc[delivered["since_launch"] == 1].copy()
        since_launch_orders["launch_week"] = ((since_launch_orders["created_at_ist"].dt.normalize() - LAUNCH_DATE).dt.days // 7 + 1).astype(int)
        customer_group = assignments.set_index("customer_id")["experiment_group"]
        since_launch_orders["experiment_group"] = since_launch_orders["customer_id"].map(customer_group).fillna("Unassigned")
        since_launch_orders["hour_band"] = np.where(since_launch_orders["is_night"] == 1, "Night", "Day")
        since_launch_orders["on_time"] = (since_launch_orders["delivered_minutes"] <= since_launch_orders["promised_minutes"]).astype(int)
        night_orders = since_launch_orders.loc[since_launch_orders["is_night"] == 1].copy()
        since_night = night_orders.copy()
        since_day = since_launch_orders.loc[since_launch_orders["is_night"] == 0].copy()

        # Customer-level experiment table retains all assigned users, including zero-order users.
        customer_night = night_orders.groupby("customer_id").agg(
            night_orders=("order_id", "size"), night_variable_cm=("variable_cm", "sum"), night_gmv=("gmv", "sum")
        )
        customer_day = since_launch_orders.loc[since_launch_orders["is_night"] == 0].groupby("customer_id").agg(
            day_orders=("order_id", "size"), day_variable_cm=("variable_cm", "sum")
        )
        exp_users = assignments.merge(customer_night, left_on="customer_id", right_index=True, how="left").merge(customer_day, left_on="customer_id", right_index=True, how="left")
        for col in ["night_orders", "night_variable_cm", "night_gmv", "day_orders", "day_variable_cm"]:
            exp_users[col] = exp_users[col].fillna(0)
        exp_users["night_orders"] = exp_users["night_orders"].astype(int)
        exp_users["day_orders"] = exp_users["day_orders"].astype(int)
        exp_summary = exp_users.groupby("experiment_group").agg(
            assigned_users=("customer_id", "size"), night_orders=("night_orders", "sum"),
            night_orders_per_user=("night_orders", "mean"), users_with_night_orders=("night_orders", lambda x: int((x > 0).sum())),
            night_variable_contribution_per_user=("night_variable_cm", "mean"), day_orders_per_user=("day_orders", "mean"),
        ).reset_index()
        group_map = exp_summary.set_index("experiment_group").to_dict(orient="index")
        free = group_map["free_delivery"]
        control = group_map["control"]
        lift_pct = (free["night_orders_per_user"] / control["night_orders_per_user"] - 1) * 100

        since_night = since_launch_orders.loc[since_launch_orders["is_night"] == 1]
        since_day = since_launch_orders.loc[since_launch_orders["is_night"] == 0]
        fixed_total = float(store_night_costs["fixed_cost"].sum())
        zero_order_store_nights = int((store_night_costs["night_orders"] == 0).sum())

        city_night = night_orders.groupby("city_clean").agg(night_orders=("order_id", "size"), variable_contribution=("variable_cm", "sum")).reset_index()
        city_fixed = store_night_costs.groupby("city_clean")["fixed_cost"].sum().rename("fixed_store_cost").reset_index()
        city_night = city_night.merge(city_fixed, on="city_clean", how="left")
        city_night["contribution_per_order"] = (city_night["variable_contribution"] - city_night["fixed_store_cost"]) / city_night["night_orders"]
        city_night["total_contribution"] = city_night["variable_contribution"] - city_night["fixed_store_cost"]
        city_night = city_night.sort_values("contribution_per_order")

        city_gmv = since_launch_orders.groupby("city_clean").agg(delivered_orders=("order_id", "size"), gross_gmv=("gmv", "sum"), refunded_gmv=("refund_gmv", "sum"), net_gmv=("net_gmv", "sum")).reset_index().sort_values("net_gmv", ascending=False)
        hour_summary = since_night.groupby("hour").agg(orders=("order_id", "size"), avg_gmv=("gmv", "mean"), variable_cm_per_order=("variable_cm", "mean")).reset_index().sort_values("hour")

        q1 = int(len(delivered))
        q2 = city_gmv[["city_clean", "delivered_orders", "gross_gmv", "refunded_gmv", "net_gmv"]]
        q3 = float(len(since_night) / len(since_launch_orders) * 100)
        q4 = {"night": float(since_night["gmv"].mean()), "day": float(since_day["gmv"].mean())}
        q5 = {"night": float(since_night["delivered_minutes"].le(since_night["promised_minutes"]).mean() * 100), "day": float(since_day["delivered_minutes"].le(since_day["promised_minutes"]).mean() * 100)}
        q6 = {"night": float((since_night["variable_cm"].sum() - fixed_total) / len(since_night)), "day": float(since_day["variable_cm"].mean())}
        q7 = city_night.iloc[0].to_dict()
        night_repeat_customers = since_night.groupby("customer_id").size()
        q8 = float((night_repeat_customers >= 2).mean() * 100)
        q9 = {"night": float(since_night["refund_gmv"].sum() / since_night["gmv"].sum() * 100), "day": float(since_day["refund_gmv"].sum() / since_day["gmv"].sum() * 100)}
        q10 = duplicate_rows_removed
        q11 = int(audit["is_utc"].sum())
        q12 = {"free_delivery": float(free["night_orders_per_user"]), "control": float(control["night_orders_per_user"]), "lift_pct": float(lift_pct), "free_users": int(free["assigned_users"]), "control_users": int(control["assigned_users"]), "free_night_orders": int(free["night_orders"]), "control_night_orders": int(control["night_orders"])}

        # Experiment-level inference, using assigned-user as the unit of analysis.
        treated = exp_users.loc[exp_users["experiment_group"] == "free_delivery"]
        untreated = exp_users.loc[exp_users["experiment_group"] == "control"]
        experiment_tests = {
            "night_orders_per_user": _welch_summary(treated["night_orders"], untreated["night_orders"]),
            "night_variable_contribution_per_user": _welch_summary(treated["night_variable_cm"], untreated["night_variable_cm"]),
            "day_orders_per_user": _welch_summary(treated["day_orders"], untreated["day_orders"]),
        }
        # Cluster-robust delta-method inference for order-weighted AOV.
        def ratio_mean_ci(frame: pd.DataFrame) -> tuple[float, float]:
            denom_mean = float(frame["night_orders"].mean())
            ratio = float(frame["night_gmv"].sum() / frame["night_orders"].sum())
            influence = frame["night_gmv"].astype(float) - ratio * frame["night_orders"].astype(float)
            se = float(np.sqrt(influence.var(ddof=1) / len(frame) / (denom_mean ** 2)))
            return ratio, se
        free_aov, free_aov_se = ratio_mean_ci(treated)
        control_aov, control_aov_se = ratio_mean_ci(untreated)
        aov_diff = free_aov - control_aov
        aov_se_diff = float(np.sqrt(free_aov_se ** 2 + control_aov_se ** 2))
        aov_z = aov_diff / aov_se_diff if aov_se_diff else 0.0
        experiment_tests["night_aov"] = {
            "free_aov": free_aov, "control_aov": control_aov, "difference": aov_diff,
            "ci95_low": float(aov_diff - 1.96 * aov_se_diff),
            "ci95_high": float(aov_diff + 1.96 * aov_se_diff),
            "p_value": float(2 * stats.norm.sf(abs(aov_z))),
            "method": "Customer-clustered delta method for the ratio of total GMV to total night orders",
        }
        # Daytime habit bonus: compare assigned customers with and without any night order.
        with_night = exp_users.loc[exp_users["night_orders"] > 0, "day_orders"]
        without_night = exp_users.loc[exp_users["night_orders"] == 0, "day_orders"]
        experiment_tests["daytime_orders_by_night_customer"] = _welch_summary(with_night, without_night)
        experiment_tests["daytime_orders_by_night_customer"]["night_customer_count"] = int(len(with_night))
        experiment_tests["daytime_orders_by_night_customer"]["no_night_customer_count"] = int(len(without_night))
        free_convert = int((treated["night_orders"] > 0).sum())
        control_convert = int((untreated["night_orders"] > 0).sum())
        p1, p0 = free_convert / len(treated), control_convert / len(untreated)
        pooled = (free_convert + control_convert) / (len(treated) + len(untreated))
        z_value = (p1 - p0) / np.sqrt(pooled * (1 - pooled) * (1 / len(treated) + 1 / len(untreated)))
        p_conversion = float(2 * stats.norm.sf(abs(z_value)))
        se_conversion = np.sqrt(p1 * (1 - p1) / len(treated) + p0 * (1 - p0) / len(untreated))
        ci_conversion = [float((p1 - p0 - 1.96 * se_conversion) * 100), float((p1 - p0 + 1.96 * se_conversion) * 100)]
        experiment_tests["night_conversion"] = {
            "free_rate_pct": float(p1 * 100), "control_rate_pct": float(p0 * 100),
            "difference_percentage_points": float((p1 - p0) * 100),
            "ci95_percentage_points": ci_conversion, "p_value": p_conversion,
            "free_users_with_night_order": free_convert, "control_users_with_night_order": control_convert,
        }
        pre_launch = delivered.loc[delivered["created_at_ist"] < LAUNCH_DATE].groupby("customer_id").agg(
            prelaunch_orders=("order_id", "size"), prelaunch_gmv=("gmv", "sum")
        )
        pre_users = assignments.merge(pre_launch, left_on="customer_id", right_index=True, how="left").fillna({"prelaunch_orders": 0, "prelaunch_gmv": 0})
        experiment_tests["prelaunch_orders_per_user"] = _welch_summary(
            pre_users.loc[pre_users["experiment_group"] == "free_delivery", "prelaunch_orders"],
            pre_users.loc[pre_users["experiment_group"] == "control", "prelaunch_orders"],
        )
        experiment_tests["prelaunch_gmv_per_user"] = _welch_summary(
            pre_users.loc[pre_users["experiment_group"] == "free_delivery", "prelaunch_gmv"],
            pre_users.loc[pre_users["experiment_group"] == "control", "prelaunch_gmv"],
        )
        customer_city = customers[["customer_id", "city"]].copy()
        customer_city["city_clean"] = customer_city["city"].astype(str).str.strip().str.lower().map(CITY_ALIASES)
        city_mix = assignments[["customer_id", "experiment_group"]].merge(customer_city[["customer_id", "city_clean"]], on="customer_id", how="left")
        if city_mix["city_clean"].isna().any():
            raise ValueError("Missing customer city for one or more assigned users")
        city_mix_table = pd.crosstab(city_mix["city_clean"], city_mix["experiment_group"])
        chi2, city_mix_p, city_mix_dof, _ = stats.chi2_contingency(city_mix_table)
        experiment_tests["city_mix"] = {"chi_square": float(chi2), "degrees_of_freedom": int(city_mix_dof), "p_value": float(city_mix_p)}
        # Weekly order-per-assigned-user trend, preserving the 8-week treatment window.
        night_orders["launch_week"] = ((night_orders["created_at_ist"].dt.normalize() - LAUNCH_DATE).dt.days // 7 + 1)
        user_group = assignments.set_index("customer_id")["experiment_group"]
        weekly_counts = night_orders.groupby(["launch_week", night_orders["customer_id"].map(user_group)]).size().unstack(fill_value=0)
        group_sizes = assignments["experiment_group"].value_counts()
        weekly_per_user = weekly_counts.div(group_sizes, axis=1).reset_index()
        weekly_records = weekly_per_user.to_dict(orient="records")
        if len(weekly_per_user) >= 2 and {"free_delivery", "control"}.issubset(weekly_per_user.columns):
            week1 = weekly_per_user.iloc[0]
            week_last = weekly_per_user.iloc[-1]
            weekly_effect = {
                "week1_relative_lift_pct": float((week1["free_delivery"] / week1["control"] - 1) * 100),
                "week_last_relative_lift_pct": float((week_last["free_delivery"] / week_last["control"] - 1) * 100),
            }
        else:
            weekly_effect = {}
        weekly_total_orders = night_orders.groupby("launch_week").size().sort_index()
        week_x = weekly_total_orders.index.to_numpy(dtype=float)
        week_y = weekly_total_orders.to_numpy(dtype=float)
        if len(week_y) >= 2:
            trend = np.polyfit(week_x, week_y, 1)
            forecast_weeks = np.arange(int(week_x.max()) + 1, int(week_x.max()) + 5, dtype=float)
            forecast_values = np.maximum(0, np.polyval(trend, forecast_weeks))
            recent_four_avg = float(weekly_total_orders.tail(4).mean())
            four_week_forecast = {
                "method": "OLS linear trend on the eight observed weekly night-order totals; planning baseline only",
                "weekly_history": [{"week": int(k), "orders": int(v)} for k, v in weekly_total_orders.items()],
                "forecast": [{"week": int(k), "orders": int(round(v))} for k, v in zip(forecast_weeks, forecast_values)],
                "four_week_total": int(round(float(forecast_values.sum()))),
                "recent_four_week_average_total": int(round(recent_four_avg * 4)),
            }
        else:
            four_week_forecast = {"method": "Not enough weekly observations", "forecast": [], "four_week_total": None}

        # M5 dashboard drill-down: filterable city × hour × week × experiment group.
        drill = since_launch_orders.groupby(["city_clean", "hour", "hour_band", "launch_week", "experiment_group"], dropna=False).agg(
            order_count=("order_id", "size"), unique_customers=("customer_id", "nunique"),
            gross_gmv=("gmv", "sum"), refund_gmv=("refund_gmv", "sum"), net_gmv=("net_gmv", "sum"),
            variable_contribution=("variable_cm", "sum"), allocated_store_cost=("store_cost_alloc", "sum"),
            contribution_total=("cm_after_store_as_spec", "sum"), on_time_orders=("on_time", "sum"),
        ).reset_index()
        drill["average_order_value"] = drill["gross_gmv"] / drill["order_count"]
        drill["refund_rate_pct"] = np.where(drill["gross_gmv"] > 0, drill["refund_gmv"] / drill["gross_gmv"] * 100, 0)
        drill["contribution_per_order"] = drill["contribution_total"] / drill["order_count"]
        drill["on_time_pct"] = drill["on_time_orders"] / drill["order_count"] * 100
        drill = drill.sort_values(["city_clean", "launch_week", "hour", "experiment_group"])
        # Customer-level filter table lets the dashboard calculate repeat rate
        # correctly after arbitrary combinations of city, hour, week and group.
        # The app rolls these rows up by customer_id after applying the filters.
        customer_filter_detail = since_launch_orders.groupby(
            ["customer_id", "city_clean", "hour_band", "launch_week", "experiment_group"],
            dropna=False,
        ).agg(order_count=("order_id", "size")).reset_index()

        # SQL analysis tables. Q6/Q7 subtract every enabled store-night cost,
        # including zero-order nights; the table explicitly includes those nights.
        db_path = output_dir / "zippto_analysis.sqlite"
        if db_path.exists():
            db_path.unlink()
        with sqlite3.connect(db_path) as con:
            audit.to_sql("raw_order_audit", con, if_exists="replace", index=False)
            delivered.to_sql("cleaned_orders", con, if_exists="replace", index=False)
            assignments.to_sql("experiment_assignment", con, if_exists="replace", index=False)
            store_night_costs.to_sql("store_night_costs", con, if_exists="replace", index=False)
            con.executescript("CREATE INDEX idx_clean_customer ON cleaned_orders(customer_id); CREATE INDEX idx_clean_date_city ON cleaned_orders(order_date, city_clean); CREATE INDEX idx_experiment_customer ON experiment_assignment(customer_id);")
            sql_results = execute_sql_file(con, sql_path)

        raw_exact_duplicate_rows = int(orders.drop(columns=["is_utc", "created_at_ist", "order_date", "hour", "city_clean"], errors="ignore").duplicated().sum())
        city_alias_rows = int((~orders["city"].isin(stores["city"].unique())).sum())
        delivered_test_rows = int(((deduped["status"] == "DELIVERED") & deduped["is_test"]).sum())
        missing_delivered_minutes = int(delivered["delivered_minutes"].isna().sum())
        quality = [
            ("Raw order rows", raw_rows),
            ("Unique order IDs after de-duplication", int(deduped["order_id"].nunique())),
            ("Duplicate rows removed", duplicate_rows_removed),
            ("Exact raw duplicate rows", raw_exact_duplicate_rows),
            ("Conflicting duplicate groups", conflicting_duplicate_groups),
            ("Rows with non-canonical city labels", city_alias_rows),
            ("Raw UTC-stamped rows", q11),
            ("Raw naive timestamps treated as IST", int((~orders["is_utc"]).sum())),
            ("Timestamp parse failures after normalisation", int(orders["created_at_ist"].isna().sum())),
            ("Raw test rows", int(orders["is_test"].sum())),
            ("Unique test rows", int(deduped["is_test"].sum())),
            ("Test delivered rows excluded", delivered_test_rows),
            ("Delivered rows missing delivery minutes", missing_delivered_minutes),
            ("Clean delivered orders", q1),
            ("Unique non-test refund rows", len(refunded)),
            ("Unmatched refund rows", unmatched_refunds),
            ("Since-launch delivered orders", len(since_launch_orders)),
            ("Since-launch night orders", len(since_night)),
            ("Night-enabled stores", len(enabled_stores)),
            ("Calendar nights since launch", len(calendar_nights)),
            ("Store-nights in fixed-cost ledger", len(store_night_costs)),
            ("Zero-order store-nights", zero_order_store_nights),
            ("Total night-store fixed cost (INR)", fixed_total),
        ]
        quality_df = pd.DataFrame(quality, columns=["Check", "Result"])

        answer_rows = [
            ("Q1", "Clean delivered orders (all 16 weeks)", f"{q1:,}"),
            ("Q2", "Net GMV by city since launch", "; ".join(f"{r.city_clean}: ₹{r.net_gmv:,.2f}" for r in q2.itertuples())),
            ("Q3", "Night orders as share of since-launch delivered orders", f"{q3:.2f}%"),
            ("Q4", "Night / day average order value", f"₹{q4['night']:.2f} / ₹{q4['day']:.2f}"),
            ("Q5", "Night / day on-time rate", f"{q5['night']:.2f}% / {q5['day']:.2f}%"),
            ("Q6", "Night / day contribution per order", f"₹{q6['night']:.2f} / ₹{q6['day']:.2f}"),
            ("Q7", "City with most negative night contribution per order", f"{q7['city_clean']}: ₹{q7['contribution_per_order']:.2f}"),
            ("Q8", "Night repeat rate", f"{q8:.2f}%"),
            ("Q9", "Night / day refund rate", f"{q9['night']:.2f}% / {q9['day']:.2f}%"),
            ("Q10", "Duplicate order rows removed", f"{q10:,}"),
            ("Q11", "Raw rows with UTC timestamps", f"{q11:,}"),
            ("Q12", "Night orders per assigned user; relative lift", f"Free {q12['free_delivery']:.4f}; Control {q12['control']:.4f}; Lift {q12['lift_pct']:.2f}%"),
        ]
        answer_df = pd.DataFrame(answer_rows, columns=["Question", "Business question", "Verified answer"])

        # Refund sensitivity is reported separately from the exact supplied net-revenue formula.
        refund_adjusted_night = (since_night["variable_cm"].sum() - costs["gross_margin_on_goods"] * since_night["refund_gmv"].sum() - fixed_total) / len(since_night)
        refund_adjusted_day = (since_day["variable_cm"].sum() - costs["gross_margin_on_goods"] * since_day["refund_gmv"].sum()) / len(since_day)
        cities_payload = []
        for row in city_gmv.itertuples():
            cm_row = city_night.loc[city_night.city_clean == row.city_clean]
            cm = cm_row.iloc[0] if len(cm_row) else None
            cities_payload.append({
                "city": row.city_clean, "delivered_orders": int(row.delivered_orders),
                "gross_gmv": float(row.gross_gmv), "refunded_gmv": float(row.refunded_gmv), "net_gmv": float(row.net_gmv),
                "night_orders": int(cm.night_orders) if cm is not None else 0,
                "night_variable_contribution": float(cm.variable_contribution) if cm is not None else 0.0,
                "night_fixed_cost": float(cm.fixed_store_cost) if cm is not None else 0.0,
                "night_contribution_per_order": float(cm.contribution_per_order) if cm is not None else None,
            })

        payload = {
            "project": "Zippto Night Owl",
            "source_dataset": "India AI Open Round 2 Data Analyst dataset v1.1",
            "definitions": {"night_ist": "00:00–03:59", "since_launch_ist": "2026-09-28 onward", "currency": "INR"},
            "metrics": {
                "clean_delivered_orders": q1, "since_launch_delivered_orders": int(len(since_launch_orders)),
                "night_orders": int(len(since_night)), "night_share_pct": q3,
                "night_aov": q4["night"], "day_aov": q4["day"],
                "night_on_time_pct": q5["night"], "day_on_time_pct": q5["day"],
                "night_contribution_per_order": q6["night"], "day_contribution_per_order": q6["day"],
                "night_repeat_rate_pct": q8, "night_refund_rate_pct": q9["night"], "day_refund_rate_pct": q9["day"],
                "night_fixed_cost_total": fixed_total, "night_enabled_stores": int(len(enabled_stores)),
                "calendar_nights": int(len(calendar_nights)), "store_nights": int(len(store_night_costs)),
                "zero_order_store_nights": zero_order_store_nights,
                "refund_adjusted_night_contribution_per_order_sensitivity": float(refund_adjusted_night),
                "refund_adjusted_day_contribution_per_order_sensitivity": float(refund_adjusted_day),
            },
            "experiment": {
                "groups": exp_summary.to_dict(orient="records"), "lift_pct": q12["lift_pct"],
                "tests": experiment_tests, "weekly_per_user": weekly_records, "weekly_effect": weekly_effect,
                "four_week_demand_forecast": four_week_forecast,
            },
            "cities": cities_payload,
            "night_by_hour": hour_summary.to_dict(orient="records"),
            "answers": {"Q1": q1, "Q2": q2.to_dict(orient="records"), "Q3": q3, "Q4": q4, "Q5": q5, "Q6": q6, "Q7": q7, "Q8": q8, "Q9": q9, "Q10": q10, "Q11": q11, "Q12": q12},
            "data_quality": {"raw_order_rows": raw_rows, "duplicate_rows_removed": duplicate_rows_removed, "exact_raw_duplicate_rows": raw_exact_duplicate_rows, "conflicting_duplicate_groups": conflicting_duplicate_groups, "city_alias_rows": city_alias_rows, "utc_rows": q11, "raw_test_rows": int(orders["is_test"].sum()), "unique_test_rows": int(deduped["is_test"].sum()), "test_delivered_rows_excluded": delivered_test_rows, "delivered_missing_minutes": missing_delivered_minutes, "refund_rows_linked": len(refunded), "unmatched_refunds": unmatched_refunds},
            "sql_results": sql_results,
        }
        payload = _json_safe(payload)
        dashboard_json = json.dumps(payload, indent=2, ensure_ascii=False)
        (output_dir / "dashboard_data.json").write_text(dashboard_json, encoding="utf-8")
        with gzip.open(output_dir / "dashboard_data.json.gz", "wt", encoding="utf-8") as compressed_json:
            compressed_json.write(dashboard_json)
        q2.to_csv(output_dir / "q2_net_gmv_by_city.csv", index=False)
        city_night.to_csv(output_dir / "city_night_margin.csv", index=False)
        exp_summary.to_csv(output_dir / "experiment_results.csv", index=False)
        answer_df.to_csv(output_dir / "answer_table.csv", index=False)
        quality_df.to_csv(output_dir / "data_quality.csv", index=False)
        store_night_costs.to_csv(output_dir / "store_night_costs.csv", index=False)
        weekly_per_user.to_csv(output_dir / "weekly_experiment.csv", index=False)
        drill.to_csv(output_dir / "dashboard_drilldown.csv", index=False)
        drill.to_csv(output_dir / "dashboard_drilldown.csv.xz", index=False, compression="xz")
        customer_filter_detail.to_csv(output_dir / "customer_filter_detail.csv.xz", index=False, compression="xz")
        pd.DataFrame(sql_results["M1"]).to_csv(output_dir / "hour_unit_economics.csv", index=False)
        pd.DataFrame(sql_results["M2"]).to_csv(output_dir / "city_hour_unit_economics.csv", index=False)
        orders.loc[~orders["city"].isin(stores["city"].unique()), "city"].value_counts().rename_axis("raw_city_label").reset_index(name="rows").to_csv(output_dir / "city_aliases.csv", index=False)
        manifest = {
            "source_files": sorted(REQUIRED_FILES),
            "input_zip_sha256": hashlib.sha256(input_path.read_bytes()).hexdigest() if input_path.is_file() else None,
            "generated_at_utc": pd.Timestamp.utcnow().isoformat(),
            "python_pandas": pd.__version__, "sql_query_count": len(sql_results),
        }
        (output_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        return payload
    finally:
        if temp is not None:
            temp.cleanup()


def execute_sql_file(con: sqlite3.Connection, sql_path: Path) -> dict[str, list[dict[str, Any]]]:
    """Execute every complete statement in the answer SQL file and capture results."""
    sql_text = sql_path.read_text(encoding="utf-8")
    buffer = ""
    results: dict[str, list[dict[str, Any]]] = {}
    statement_count = 0
    for line in sql_text.splitlines(keepends=True):
        buffer += line
        if sqlite3.complete_statement(buffer):
            statement = buffer.strip()
            buffer = ""
            if not statement or not re.search(r"\bSELECT\b", statement, flags=re.I):
                continue
            match = re.search(r"--\s*((?:Q|M)\d+)\b", statement)
            label = match.group(1) if match else f"QUERY_{statement_count + 1}"
            cursor = con.execute(statement)
            columns = [d[0] for d in cursor.description or []]
            rows = [dict(zip(columns, row)) for row in cursor.fetchall()]
            results[label] = _json_safe(rows)
            statement_count += 1
    if buffer.strip():
        raise ValueError("SQL file ends with an incomplete statement")
    expected = {f"Q{i}" for i in range(1, 13)} | {"M1", "M2"}
    missing = expected - set(results)
    if missing:
        raise ValueError(f"SQL results missing required queries: {', '.join(sorted(missing))}")
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Dataset ZIP file or extracted dataset directory")
    parser.add_argument("--output", default="outputs", help="Output directory (default: outputs)")
    parser.add_argument("--sql", default="sql/answers.sql", help="SQL file (default: sql/answers.sql)")
    args = parser.parse_args()
    data = run_analysis(Path(args.input), Path(args.output), Path(args.sql))
    m = data["metrics"]
    print("ANALYSIS COMPLETE")
    print(f"Clean delivered orders: {m['clean_delivered_orders']:,}")
    print(f"Since-launch night orders: {m['night_orders']:,} ({m['night_share_pct']:.2f}%)")
    print(f"Night/day contribution per order: ₹{m['night_contribution_per_order']:.2f} / ₹{m['day_contribution_per_order']:.2f}")
    print(f"SQL queries executed: {len(data['sql_results'])}")
    print(f"Outputs: {Path(args.output).resolve()}")


if __name__ == "__main__":
    main()