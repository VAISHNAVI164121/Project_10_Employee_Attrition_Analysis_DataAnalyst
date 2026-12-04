# Problem Statement & KPI Definitions — Project 10: Employee Attrition Analysis

## 1. Problem Statement
Voluntary and involuntary employee attrition increases recruitment costs, delays project delivery, and erodes institutional knowledge. HR leadership needs an end-to-end analytical pipeline (Python + Oracle SQL + Power BI) built on the IBM HR Analytics Employee Attrition dataset to:
1. Quantify attrition rates accurately across **Department**, **Tenure Band**, **Salary Band**, **OverTime**, and **Gender**.
2. Handle real-world HR data anomalies cleanly (**missing tenure**, **salary outliers**, **duplicate employee IDs**, and **single-employee departments**).
3. Surface actionable, data-backed retention insights and interactive slicers for HR business partners.

## 2. KPI Definitions

| KPI Name | Formula | Notes / Edge-Case Handling |
| --- | --- | --- |
| **Total Employees** | `COUNT(DISTINCT EmployeeNumber)` | Deduplicated by `EmployeeNumber` |
| **Attrited Employees** | `SUM(AttritionFlag)` where `Attrition = 'Yes' -> 1` | Binary flag (`1` = Left, `0` = Retained) |
| **Retained Employees** | `Total Employees - Attrited Employees` | Active headcount |
| **Attrition Rate (%)** | `(Attrited Employees / Total Employees) * 100` | Protected by `NULLIF(..., 0)` in SQL and `DIVIDE(...)` in DAX |
| **Avg Monthly Income (Clean)** | `AVERAGE(MonthlyIncomeClean)` | Negative/zero salaries imputed with dept median; IQR outliers winsorized |
| **Median Monthly Income** | `MEDIAN(MonthlyIncomeClean)` | Robust central tendency metric alongside mean |
| **Average Tenure (Years)** | `AVERAGE(YearsAtCompany)` | Missing/negative tenure kept `NULL` and excluded from numeric mean |
| **Small-Sample Dept Flag** | `1` if `DeptHeadcount < 5` else `0` | Flags single-employee (`N = 1`) departments in visuals |

## 3. Acceptance Criteria Traceability

- **Attrition rate correct by department and tenure:** Verified via `src/eda.py` (`verify_attrition_rates_manually`), `sql/03_attrition_queries.sql`, and automated unit tests (`tests/test_attrition_pipeline.py`).
- **At least 3 insights supported by charts:** 4 insights documented in `reports/insights_summary.md` and plotted in `reports/charts/*.svg`.
- **Slicers for department and gender:** Implemented in Power BI specs (`powerbi/`) and interactive `reports/dashboard_preview.html`.
