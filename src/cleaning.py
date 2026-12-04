"""Data cleaning and quality profiling for Project 10: Employee Attrition Analysis.

Handles the IBM HR Attrition dataset schema and explicitly tests/resolves:
1. Missing or non-numeric tenure (YearsAtCompany)
2. Salary outliers (negative/zero invalid salaries and IQR extreme highs)
3. Duplicate EmployeeNumber rows
4. Single-employee departments (flagged with SmallSampleDeptFlag)
"""

from __future__ import annotations

import csv
import json
import statistics
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

REQUIRED_COLUMNS = [
    "EmployeeNumber",
    "Age",
    "Gender",
    "Department",
    "JobRole",
    "Attrition",
    "MonthlyIncome",
    "YearsAtCompany",
    "OverTime",
]

TENURE_BAND_ORDER = ["0-1 Years", "2-5 Years", "6-10 Years", "10+ Years", "Unknown"]
SALARY_BAND_ORDER = [
    "Low (<3000)",
    "Lower-Mid (3000-5999)",
    "Upper-Mid (6000-9999)",
    "High (10000+)",
]


@dataclass
class DataQualityMetrics:
    """Summary of data quality checks and remediations performed during cleaning."""

    raw_row_count: int
    duplicate_employee_rows_removed: int
    missing_or_invalid_tenure_count: int
    negative_or_zero_salary_fixed: int
    iqr_salary_outliers_flagged: int
    iqr_lower_fence: float
    iqr_upper_fence: float
    single_employee_departments: list[str]
    small_sample_departments: list[str]
    clean_row_count: int
    missing_values_by_column: dict[str, int]


def _parse_optional_int(value: Any) -> int | None:
    if value is None:
        return None
    text = str(value).strip()
    if text == "" or text.upper() in {"NA", "N/A", "NULL", "NONE", "NAN"}:
        return None
    try:
        return int(float(text))
    except ValueError:
        return None


def _percentile(sorted_vals: list[float], pct: float) -> float:
    """Linear-interpolation percentile on a pre-sorted non-empty list."""
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return float(sorted_vals[0])
    k = (len(sorted_vals) - 1) * pct
    f = int(k)
    c = min(f + 1, len(sorted_vals) - 1)
    return float(sorted_vals[f] + (k - f) * (sorted_vals[c] - sorted_vals[f]))


def assign_tenure_band(years_at_company: int | None) -> str:
    """Map numeric tenure to business bands, preserving 'Unknown' for missing tenure."""
    if years_at_company is None:
        return "Unknown"
    if years_at_company <= 1:
        return "0-1 Years"
    if years_at_company <= 5:
        return "2-5 Years"
    if years_at_company <= 10:
        return "6-10 Years"
    return "10+ Years"


def assign_salary_band(monthly_income: float) -> str:
    """Map cleaned MonthlyIncome to standardized HR compensation bands."""
    if monthly_income < 3000:
        return "Low (<3000)"
    if monthly_income < 6000:
        return "Lower-Mid (3000-5999)"
    if monthly_income < 10000:
        return "Upper-Mid (6000-9999)"
    return "High (10000+)"


def assign_age_group(age: int | None) -> str:
    """Group employee age into standard workforce cohorts."""
    if age is None:
        return "Unknown"
    if age < 25:
        return "<25"
    if age < 35:
        return "25-34"
    if age < 45:
        return "35-44"
    return "45+"


def resolve_input_csv(project_root: Path) -> Path:
    """Prefer official Kaggle IBM CSV if placed in data/raw/, else fall back to sample CSV."""
    raw_dir = project_root / "data" / "raw"
    official = raw_dir / "WA_Fn-UseC_-HR-Employee-Attrition.csv"
    if official.exists():
        return official
    sample = raw_dir / "ibm_hr_attrition_sample.csv"
    if sample.exists():
        return sample
    raise FileNotFoundError(
        f"No HR attrition CSV found in {raw_dir}. Expected WA_Fn-UseC_-HR-Employee-Attrition.csv or ibm_hr_attrition_sample.csv."
    )


def clean_hr_data(
    input_csv: Path,
    output_csv: Path,
    report_md: Path | None = None,
    report_json: Path | None = None,
) -> tuple[list[dict[str, Any]], DataQualityMetrics]:
    """Clean raw IBM HR dataset, engineer analytical bands, and emit data-quality report."""
    with input_csv.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None:
            raise ValueError(f"Empty CSV file: {input_csv}")
        missing_cols = [col for col in REQUIRED_COLUMNS if col not in reader.fieldnames]
        if missing_cols:
            raise ValueError(f"Input CSV missing required columns: {missing_cols}")
        raw_rows = list(reader)

    raw_row_count = len(raw_rows)
    missing_by_col: Counter[str] = Counter()
    for row in raw_rows:
        for k, v in row.items():
            if v is None or str(v).strip() == "" or str(v).strip().upper() in {"NA", "NULL", "NAN"}:
                missing_by_col[k] += 1

    # 1. Deduplicate by EmployeeNumber
    seen_emp_ids: set[str] = set()
    dedup_rows: list[dict[str, str]] = []
    duplicate_count = 0
    for row in raw_rows:
        emp_id = str(row.get("EmployeeNumber", "")).strip()
        if not emp_id:
            continue
        if emp_id in seen_emp_ids:
            duplicate_count += 1
            continue
        seen_emp_ids.add(emp_id)
        dedup_rows.append(row)

    # 2. Compute salary distribution statistics on valid positive incomes
    valid_incomes = sorted(
        float(inc)
        for row in dedup_rows
        if (inc := _parse_optional_int(row.get("MonthlyIncome"))) is not None and inc > 0
    )
    if not valid_incomes:
        raise ValueError("No valid positive MonthlyIncome rows found in dataset.")

    q1 = _percentile(valid_incomes, 0.25)
    q3 = _percentile(valid_incomes, 0.75)
    iqr = q3 - q1
    lower_fence = max(0.0, q1 - 1.5 * iqr)
    upper_fence = q3 + 1.5 * iqr
    median_income = float(statistics.median(valid_incomes))

    # Department-level median income for invalid/negative salary imputation
    dept_incomes: dict[str, list[int]] = {}
    for row in dedup_rows:
        dept = str(row.get("Department", "")).strip() or "Unknown"
        inc = _parse_optional_int(row.get("MonthlyIncome"))
        if inc is not None and inc > 0:
            dept_incomes.setdefault(dept, []).append(inc)
    dept_median_income = {
        dept: float(statistics.median(vals)) for dept, vals in dept_incomes.items() if vals
    }

    # Department counts (for single-employee and small-sample department detection)
    dept_counts = Counter(
        str(row.get("Department", "")).strip() or "Unknown" for row in dedup_rows
    )
    single_emp_depts = sorted([d for d, cnt in dept_counts.items() if cnt == 1])
    small_sample_depts = sorted([d for d, cnt in dept_counts.items() if cnt < 5])

    # 3. Clean rows and engineer features
    missing_tenure_count = 0
    neg_salary_fixed = 0
    iqr_outlier_count = 0
    cleaned_rows: list[dict[str, Any]] = []

    for row in dedup_rows:
        dept = str(row.get("Department", "")).strip() or "Unknown"
        gender = str(row.get("Gender", "")).strip().title() or "Unknown"
        attrition_raw = str(row.get("Attrition", "")).strip().title()
        if attrition_raw not in {"Yes", "No"}:
            raise ValueError(f"Unexpected Attrition value '{attrition_raw}' for EmployeeNumber={row.get('EmployeeNumber')}")

        overtime = str(row.get("OverTime", "")).strip().title() or "No"
        age = _parse_optional_int(row.get("Age"))

        # Tenure handling: preserve NULL/empty in YearsAtCompany and flag MissingTenureFlag=1
        tenure = _parse_optional_int(row.get("YearsAtCompany"))
        if tenure is None or tenure < 0:
            missing_tenure_count += 1
            tenure = None
            tenure_missing_flag = 1
        else:
            tenure_missing_flag = 0

        # Salary handling: fix <=0 invalid salaries, winsorize IQR high outliers for clean numeric metric
        raw_income = _parse_optional_int(row.get("MonthlyIncome"))
        salary_invalid_flag = 0
        salary_outlier_flag = 0

        if raw_income is None or raw_income <= 0:
            neg_salary_fixed += 1
            salary_invalid_flag = 1
            clean_income = round(dept_median_income.get(dept, median_income), 2)
        elif raw_income > upper_fence or raw_income < lower_fence:
            iqr_outlier_count += 1
            salary_outlier_flag = 1
            clean_income = round(min(max(float(raw_income), lower_fence), upper_fence), 2)
        else:
            clean_income = float(raw_income)

        dept_headcount = dept_counts[dept]
        small_sample_flag = 1 if dept_headcount < 5 else 0

        clean_record: dict[str, Any] = {
            "EmployeeNumber": int(str(row["EmployeeNumber"]).strip()),
            "Age": age if age is not None else "",
            "AgeGroup": assign_age_group(age),
            "Gender": gender,
            "Department": dept,
            "JobRole": str(row.get("JobRole", "")).strip() or "Unknown",
            "MaritalStatus": str(row.get("MaritalStatus", "")).strip() or "Unknown",
            "BusinessTravel": str(row.get("BusinessTravel", "")).strip() or "Unknown",
            "Education": _parse_optional_int(row.get("Education")) or "",
            "EducationField": str(row.get("EducationField", "")).strip() or "Unknown",
            "JobLevel": _parse_optional_int(row.get("JobLevel")) or "",
            "JobSatisfaction": _parse_optional_int(row.get("JobSatisfaction")) or "",
            "EnvironmentSatisfaction": _parse_optional_int(row.get("EnvironmentSatisfaction")) or "",
            "WorkLifeBalance": _parse_optional_int(row.get("WorkLifeBalance")) or "",
            "DistanceFromHome": _parse_optional_int(row.get("DistanceFromHome")) or "",
            "PercentSalaryHike": _parse_optional_int(row.get("PercentSalaryHike")) or "",
            "TotalWorkingYears": _parse_optional_int(row.get("TotalWorkingYears")) or "",
            "YearsAtCompany": tenure if tenure is not None else "",
            "YearsInCurrentRole": _parse_optional_int(row.get("YearsInCurrentRole")) or 0,
            "YearsSinceLastPromotion": _parse_optional_int(row.get("YearsSinceLastPromotion")) or 0,
            "YearsWithCurrManager": _parse_optional_int(row.get("YearsWithCurrManager")) or 0,
            "OverTime": overtime,
            "OverTimeFlag": 1 if overtime == "Yes" else 0,
            "MonthlyIncomeRaw": raw_income if raw_income is not None else "",
            "MonthlyIncomeClean": clean_income,
            "Attrition": attrition_raw,
            "AttritionFlag": 1 if attrition_raw == "Yes" else 0,
            "TenureBand": assign_tenure_band(tenure),
            "SalaryBand": assign_salary_band(clean_income),
            "TenureMissingFlag": tenure_missing_flag,
            "SalaryInvalidFlag": salary_invalid_flag,
            "SalaryOutlierFlag": salary_outlier_flag,
            "DeptHeadcount": dept_headcount,
            "SmallSampleDeptFlag": small_sample_flag,
        }
        cleaned_rows.append(clean_record)

    output_csv.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(cleaned_rows[0].keys())
    with output_csv.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(cleaned_rows)

    metrics = DataQualityMetrics(
        raw_row_count=raw_row_count,
        duplicate_employee_rows_removed=duplicate_count,
        missing_or_invalid_tenure_count=missing_tenure_count,
        negative_or_zero_salary_fixed=neg_salary_fixed,
        iqr_salary_outliers_flagged=iqr_outlier_count,
        iqr_lower_fence=round(lower_fence, 2),
        iqr_upper_fence=round(upper_fence, 2),
        single_employee_departments=single_emp_depts,
        small_sample_departments=small_sample_depts,
        clean_row_count=len(cleaned_rows),
        missing_values_by_column=dict(sorted(missing_by_col.items())),
    )

    if report_json is not None:
        report_json.parent.mkdir(parents=True, exist_ok=True)
        report_json.write_text(json.dumps(asdict(metrics), indent=2), encoding="utf-8")

    if report_md is not None:
        write_data_quality_report(report_md, input_csv, output_csv, metrics)

    return cleaned_rows, metrics


def write_data_quality_report(
    report_path: Path,
    input_csv: Path,
    output_csv: Path,
    metrics: DataQualityMetrics,
) -> None:
    """Write a human-readable Markdown data-quality audit report."""
    report_path.parent.mkdir(parents=True, exist_ok=True)
    missing_lines = (
        "\n".join(f"| `{col}` | {cnt} |" for col, cnt in metrics.missing_values_by_column.items())
        if metrics.missing_values_by_column
        else "| *(none)* | 0 |"
    )
    single_depts = ", ".join(metrics.single_employee_departments) or "None"
    small_depts = ", ".join(metrics.small_sample_departments) or "None"

    content = f"""# Data Quality Report — Project 10: Employee Attrition Analysis

- **Source file:** `{input_csv.name}`
- **Cleaned output:** `{output_csv.name}`
- **Raw row count:** {metrics.raw_row_count}
- **Clean row count:** {metrics.clean_row_count}

## 1. Key Test Case Verification

| Check | Count / Value | Resolution Strategy |
| --- | ---: | --- |
| Duplicate `EmployeeNumber` rows | {metrics.duplicate_employee_rows_removed} | Removed duplicate entries keeping the first occurrence |
| Missing / invalid `YearsAtCompany` (tenure) | {metrics.missing_or_invalid_tenure_count} | Flagged `TenureMissingFlag = 1`, retained `NULL` numeric tenure, assigned `TenureBand = "Unknown"` so valid tenure bands are not distorted |
| Invalid `MonthlyIncome` (`<= 0` or non-numeric) | {metrics.negative_or_zero_salary_fixed} | Flagged `SalaryInvalidFlag = 1` and imputed `MonthlyIncomeClean` with department median salary |
| IQR salary outliers (`< {metrics.iqr_lower_fence}` or `> {metrics.iqr_upper_fence}`) | {metrics.iqr_salary_outliers_flagged} | Flagged `SalaryOutlierFlag = 1`, preserved `MonthlyIncomeRaw`, and winsorized `MonthlyIncomeClean` at IQR fence for unbiased mean salary reporting |
| Single-employee departments (`N = 1`) | {len(metrics.single_employee_departments)} ({single_depts}) | Retained in dataset with `SmallSampleDeptFlag = 1` (`DeptHeadcount < 5`) so dashboards warn against 0%/100% rate over-interpretation |

## 2. Raw Missing Values by Column

| Column | Missing / NA Count |
| --- | ---: |
{missing_lines}

## 3. Small-Sample Department Advisory

Departments with fewer than 5 employees (`SmallSampleDeptFlag = 1`): **{small_depts}**.
In executive reporting and Power BI visuals, these departments are displayed with headcount (`N`) alongside attrition percentage to prevent misleading rate spikes.
"""
    report_path.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    in_csv = resolve_input_csv(root)
    out_csv = root / "data" / "processed" / "employee_attrition_clean.csv"
    dq_md = root / "reports" / "data_quality_report.md"
    dq_json = root / "reports" / "data_quality_metrics.json"
    _, dq = clean_hr_data(in_csv, out_csv, dq_md, dq_json)
    print(f"Cleaned {dq.raw_row_count} -> {dq.clean_row_count} rows. Report saved to {dq_md}")
