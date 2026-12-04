# Data Quality Report — Project 10: Employee Attrition Analysis

- **Source file:** `ibm_hr_attrition_sample.csv`
- **Cleaned output:** `employee_attrition_clean.csv`
- **Raw row count:** 402
- **Clean row count:** 401

## 1. Key Test Case Verification

| Check | Count / Value | Resolution Strategy |
| --- | ---: | --- |
| Duplicate `EmployeeNumber` rows | 1 | Removed duplicate entries keeping the first occurrence |
| Missing / invalid `YearsAtCompany` (tenure) | 2 | Flagged `TenureMissingFlag = 1`, retained `NULL` numeric tenure, assigned `TenureBand = "Unknown"` so valid tenure bands are not distorted |
| Invalid `MonthlyIncome` (`<= 0` or non-numeric) | 1 | Flagged `SalaryInvalidFlag = 1` and imputed `MonthlyIncomeClean` with department median salary |
| IQR salary outliers (`< 0.0` or `> 27831.75`) | 1 | Flagged `SalaryOutlierFlag = 1`, preserved `MonthlyIncomeRaw`, and winsorized `MonthlyIncomeClean` at IQR fence for unbiased mean salary reporting |
| Single-employee departments (`N = 1`) | 1 (Legal & Compliance) | Retained in dataset with `SmallSampleDeptFlag = 1` (`DeptHeadcount < 5`) so dashboards warn against 0%/100% rate over-interpretation |

## 2. Raw Missing Values by Column

| Column | Missing / NA Count |
| --- | ---: |
| `YearsAtCompany` | 2 |

## 3. Small-Sample Department Advisory

Departments with fewer than 5 employees (`SmallSampleDeptFlag = 1`): **Legal & Compliance**.
In executive reporting and Power BI visuals, these departments are displayed with headcount (`N`) alongside attrition percentage to prevent misleading rate spikes.
