# Executive Insights Summary — Employee Attrition Analysis

## Headline KPIs
- **Total Employees (Cleaned):** 401
- **Attrited Employees:** 86 (**21.45%** overall attrition rate)
- **Avg Monthly Income (Attrited vs. Retained):** $7,592.85 vs. $8,797.65
- **Average Tenure:** 5.42 years (excluding missing-tenure records)
- **Manual Verification Check:** Passed (`86/401 = 21.45%`)

## Key Data-Backed Insights

1. **Overtime is a Major Attrition Driver:** Employees working overtime (`OverTime = Yes`) experience **31.67%** attrition (38/120) compared to **17.08%** among non-overtime staff (see `04_attrition_by_overtime_gender.svg`).
2. **Early-Tenure Vulnerability:** New hires in the `0-1 Years` tenure band have **27.27%** attrition compared to **17.57%** for employees with `10+ Years` at the company (see `02_attrition_by_tenure.svg`).
3. **Compensation Compression Effect:** The `Low (<3000)` monthly income band shows **31.91%** attrition vs. **18.9%** in the `High (10000+)` band (see `03_attrition_by_salary_band.svg`).
4. **Departmental Risk Concentration:** Among standard-sized departments (`N >= 5`), **Sales** leads attrition at **25.38%** (33/130), whereas **Research & Development** has **18.95%** (47/248). Small-sample/single-employee departments flagged separately: Legal & Compliance (N=1, 100.0%) (see `01_attrition_by_department.svg`).

## Recommended HR Actions
- Audit overtime scheduling and workload balance in high-attrition roles (`Sales Representative`, `Laboratory Technician`).
- Strengthen 90-day and 1-year onboarding check-ins and manager coaching for `0-1 Years` tenure cohorts.
- Benchmark `Low (<3000)` compensation bands against market medians during annual merit cycles.
