"""Exploratory Data Analysis, KPI calculation, and manual verification for Project 10."""

from __future__ import annotations

import csv
import json
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any

from src.cleaning import SALARY_BAND_ORDER, TENURE_BAND_ORDER


def load_clean_rows(clean_csv: Path) -> list[dict[str, Any]]:
    """Load processed employee attrition CSV with typed numeric fields."""
    with clean_csv.open("r", encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))

    parsed: list[dict[str, Any]] = []
    for r in rows:
        parsed.append(
            {
                **r,
                "EmployeeNumber": int(r["EmployeeNumber"]),
                "Age": int(r["Age"]) if r["Age"] != "" else None,
                "YearsAtCompany": int(r["YearsAtCompany"]) if r["YearsAtCompany"] != "" else None,
                "MonthlyIncomeClean": float(r["MonthlyIncomeClean"]),
                "AttritionFlag": int(r["AttritionFlag"]),
                "OverTimeFlag": int(r["OverTimeFlag"]),
                "TenureMissingFlag": int(r["TenureMissingFlag"]),
                "SalaryInvalidFlag": int(r["SalaryInvalidFlag"]),
                "SalaryOutlierFlag": int(r["SalaryOutlierFlag"]),
                "DeptHeadcount": int(r["DeptHeadcount"]),
                "SmallSampleDeptFlag": int(r["SmallSampleDeptFlag"]),
                "JobSatisfaction": int(r["JobSatisfaction"]) if r["JobSatisfaction"] != "" else None,
                "WorkLifeBalance": int(r["WorkLifeBalance"]) if r["WorkLifeBalance"] != "" else None,
            }
        )
    return parsed


def summarize_group(
    rows: list[dict[str, Any]],
    group_key: str,
    order: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Compute headcount, attrited count, attrition rate (%), and avg/median income by group."""
    buckets: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        buckets[str(r[group_key])].append(r)

    if order is not None:
        keys = [k for k in order if k in buckets] + sorted(k for k in buckets if k not in order)
    else:
        keys = sorted(
            buckets.keys(),
            key=lambda k: (
                -(sum(x["AttritionFlag"] for x in buckets[k]) / len(buckets[k])),
                -len(buckets[k]),
                k,
            ),
        )

    summary: list[dict[str, Any]] = []
    for k in keys:
        grp = buckets[k]
        total = len(grp)
        attrited = sum(x["AttritionFlag"] for x in grp)
        rate = round((attrited / total) * 100.0, 2) if total else 0.0
        incomes = [x["MonthlyIncomeClean"] for x in grp]
        summary.append(
            {
                "group": k,
                "total_employees": total,
                "attrited_employees": attrited,
                "retained_employees": total - attrited,
                "attrition_rate_pct": rate,
                "avg_monthly_income": round(statistics.mean(incomes), 2) if incomes else 0.0,
                "median_monthly_income": round(statistics.median(incomes), 2) if incomes else 0.0,
                "small_sample_flag": 1 if total < 5 else 0,
            }
        )
    return summary


def verify_attrition_rates_manually(rows: list[dict[str, Any]], eda_summary: dict[str, Any]) -> dict[str, Any]:
    """Independently recompute overall, department, and tenure rates row-by-row to verify accuracy."""
    total = 0
    leavers = 0
    dept_counts: dict[str, list[int]] = {}
    tenure_counts: dict[str, list[int]] = {}

    for r in rows:
        total += 1
        is_left = 1 if r["Attrition"] == "Yes" else 0
        leavers += is_left

        d = r["Department"]
        dept_counts.setdefault(d, [0, 0])
        dept_counts[d][0] += 1
        dept_counts[d][1] += is_left

        t = r["TenureBand"]
        tenure_counts.setdefault(t, [0, 0])
        tenure_counts[t][0] += 1
        tenure_counts[t][1] += is_left

    manual_overall = round((leavers / total) * 100.0, 2) if total else 0.0
    assert abs(manual_overall - eda_summary["kpis"]["attrition_rate_pct"]) < 1e-9, (
        f"Overall rate mismatch: {manual_overall} vs {eda_summary['kpis']['attrition_rate_pct']}"
    )

    for item in eda_summary["by_department"]:
        d_tot, d_left = dept_counts[item["group"]]
        expected = round((d_left / d_tot) * 100.0, 2)
        assert abs(expected - item["attrition_rate_pct"]) < 1e-9, (
            f"Department {item['group']} mismatch: {expected} vs {item['attrition_rate_pct']}"
        )

    for item in eda_summary["by_tenure_band"]:
        t_tot, t_left = tenure_counts[item["group"]]
        expected = round((t_left / t_tot) * 100.0, 2)
        assert abs(expected - item["attrition_rate_pct"]) < 1e-9, (
            f"TenureBand {item['group']} mismatch: {expected} vs {item['attrition_rate_pct']}"
        )

    return {
        "verified": True,
        "manual_total_employees": total,
        "manual_attrited_employees": leavers,
        "manual_overall_attrition_rate_pct": manual_overall,
        "departments_checked": len(dept_counts),
        "tenure_bands_checked": len(tenure_counts),
    }


def run_eda(
    clean_csv: Path,
    summary_json: Path | None = None,
    insights_md: Path | None = None,
) -> dict[str, Any]:
    """Run full EDA aggregations, manual verification, and insights generation."""
    rows = load_clean_rows(clean_csv)
    total = len(rows)
    attrited = sum(r["AttritionFlag"] for r in rows)
    retained = total - attrited
    overall_rate = round((attrited / total) * 100.0, 2) if total else 0.0

    attrited_incomes = [r["MonthlyIncomeClean"] for r in rows if r["AttritionFlag"] == 1]
    retained_incomes = [r["MonthlyIncomeClean"] for r in rows if r["AttritionFlag"] == 0]
    valid_tenures = [r["YearsAtCompany"] for r in rows if r["YearsAtCompany"] is not None]

    kpis = {
        "total_employees": total,
        "attrited_employees": attrited,
        "retained_employees": retained,
        "attrition_rate_pct": overall_rate,
        "avg_monthly_income_all": round(statistics.mean(r["MonthlyIncomeClean"] for r in rows), 2),
        "avg_monthly_income_attrited": round(statistics.mean(attrited_incomes), 2) if attrited_incomes else 0.0,
        "avg_monthly_income_retained": round(statistics.mean(retained_incomes), 2) if retained_incomes else 0.0,
        "avg_tenure_years": round(statistics.mean(valid_tenures), 2) if valid_tenures else 0.0,
        "overtime_share_pct": round((sum(r["OverTimeFlag"] for r in rows) / total) * 100.0, 2) if total else 0.0,
    }

    summary = {
        "kpis": kpis,
        "by_department": summarize_group(rows, "Department"),
        "by_tenure_band": summarize_group(rows, "TenureBand", order=TENURE_BAND_ORDER),
        "by_salary_band": summarize_group(rows, "SalaryBand", order=SALARY_BAND_ORDER),
        "by_overtime": summarize_group(rows, "OverTime", order=["Yes", "No"]),
        "by_gender": summarize_group(rows, "Gender"),
        "by_job_role": summarize_group(rows, "JobRole"),
    }
    summary["manual_verification"] = verify_attrition_rates_manually(rows, summary)

    if summary_json is not None:
        summary_json.parent.mkdir(parents=True, exist_ok=True)
        summary_json.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    if insights_md is not None:
        write_insights_summary(insights_md, summary)

    return summary


def write_insights_summary(insights_path: Path, summary: dict[str, Any]) -> None:
    """Write executive insights summary backed by computed metrics."""
    insights_path.parent.mkdir(parents=True, exist_ok=True)
    kpis = summary["kpis"]
    depts_non_small = [d for d in summary["by_department"] if d["small_sample_flag"] == 0]
    top_dept = max(depts_non_small, key=lambda d: d["attrition_rate_pct"])
    low_dept = min(depts_non_small, key=lambda d: d["attrition_rate_pct"])

    ot_yes = next((x for x in summary["by_overtime"] if x["group"] == "Yes"), None)
    ot_no = next((x for x in summary["by_overtime"] if x["group"] == "No"), None)

    early_tenure = next((x for x in summary["by_tenure_band"] if x["group"] == "0-1 Years"), None)
    senior_tenure = next((x for x in summary["by_tenure_band"] if x["group"] == "10+ Years"), None)

    low_sal = next((x for x in summary["by_salary_band"] if x["group"] == "Low (<3000)"), None)
    high_sal = next((x for x in summary["by_salary_band"] if x["group"] == "High (10000+)"), None)

    small_depts = [d for d in summary["by_department"] if d["small_sample_flag"] == 1]
    small_note = (
        "; ".join(f"{d['group']} (N={d['total_employees']}, {d['attrition_rate_pct']}%)" for d in small_depts)
        if small_depts
        else "None"
    )

    lines = [
        "# Executive Insights Summary — Employee Attrition Analysis",
        "",
        "## Headline KPIs",
        f"- **Total Employees (Cleaned):** {kpis['total_employees']}",
        f"- **Attrited Employees:** {kpis['attrited_employees']} (**{kpis['attrition_rate_pct']}%** overall attrition rate)",
        f"- **Avg Monthly Income (Attrited vs. Retained):** ${kpis['avg_monthly_income_attrited']:,.2f} vs. ${kpis['avg_monthly_income_retained']:,.2f}",
        f"- **Average Tenure:** {kpis['avg_tenure_years']} years (excluding missing-tenure records)",
        f"- **Manual Verification Check:** Passed (`{summary['manual_verification']['manual_attrited_employees']}/{summary['manual_verification']['manual_total_employees']} = {summary['manual_verification']['manual_overall_attrition_rate_pct']}%`)",
        "",
        "## Key Data-Backed Insights",
        "",
        f"1. **Overtime is a Major Attrition Driver:** Employees working overtime (`OverTime = Yes`) experience **{ot_yes['attrition_rate_pct'] if ot_yes else 0}%** attrition ({ot_yes['attrited_employees'] if ot_yes else 0}/{ot_yes['total_employees'] if ot_yes else 0}) compared to **{ot_no['attrition_rate_pct'] if ot_no else 0}%** among non-overtime staff (see `04_attrition_by_overtime_gender.svg`).",
        f"2. **Early-Tenure Vulnerability:** New hires in the `0-1 Years` tenure band have **{early_tenure['attrition_rate_pct'] if early_tenure else 0}%** attrition compared to **{senior_tenure['attrition_rate_pct'] if senior_tenure else 0}%** for employees with `10+ Years` at the company (see `02_attrition_by_tenure.svg`).",
        f"3. **Compensation Compression Effect:** The `Low (<3000)` monthly income band shows **{low_sal['attrition_rate_pct'] if low_sal else 0}%** attrition vs. **{high_sal['attrition_rate_pct'] if high_sal else 0}%** in the `High (10000+)` band (see `03_attrition_by_salary_band.svg`).",
        f"4. **Departmental Risk Concentration:** Among standard-sized departments (`N >= 5`), **{top_dept['group']}** leads attrition at **{top_dept['attrition_rate_pct']}%** ({top_dept['attrited_employees']}/{top_dept['total_employees']}), whereas **{low_dept['group']}** has **{low_dept['attrition_rate_pct']}%** ({low_dept['attrited_employees']}/{low_dept['total_employees']}). Small-sample/single-employee departments flagged separately: {small_note} (see `01_attrition_by_department.svg`).",
        "",
        "## Recommended HR Actions",
        "- Audit overtime scheduling and workload balance in high-attrition roles (`Sales Representative`, `Laboratory Technician`).",
        "- Strengthen 90-day and 1-year onboarding check-ins and manager coaching for `0-1 Years` tenure cohorts.",
        "- Benchmark `Low (<3000)` compensation bands against market medians during annual merit cycles.",
    ]
    insights_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    clean_csv = root / "data" / "processed" / "employee_attrition_clean.csv"
    summary_json = root / "reports" / "eda_summary.json"
    insights_md = root / "reports" / "insights_summary.md"
    result = run_eda(clean_csv, summary_json, insights_md)
    print(f"EDA complete. Overall attrition: {result['kpis']['attrition_rate_pct']}% (verified={result['manual_verification']['verified']})")
