-- ============================================================================
-- Project 10: Employee Attrition Analysis
-- File: 03_attrition_queries.sql
-- Target RDBMS: Oracle Database 19c / 21c / 23ai
-- Focus: Attrition by Department, Tenure Band, Salary Band, and Edge Cases
-- ============================================================================

-- Q1. Overall Attrition KPI Summary & Data Quality Audit
SELECT
    COUNT(*)                                                   AS total_employees,
    SUM(attrition_flag)                                        AS attrited_employees,
    COUNT(*) - SUM(attrition_flag)                             AS retained_employees,
    ROUND(SUM(attrition_flag) * 100.0 / NULLIF(COUNT(*), 0), 2) AS attrition_rate_pct,
    ROUND(AVG(monthly_income_clean), 2)                        AS avg_monthly_income,
    ROUND(MEDIAN(monthly_income_clean), 2)                     AS median_monthly_income,
    ROUND(AVG(years_at_company), 2)                            AS avg_tenure_years,
    SUM(tenure_missing_flag)                                   AS missing_tenure_rows,
    SUM(salary_invalid_flag)                                   AS invalid_salary_fixed_rows,
    SUM(salary_outlier_flag)                                   AS salary_outlier_rows
FROM fact_employee_attrition;

-- Q2. Attrition by Department (including Single-Employee Department Flag)
SELECT
    d.department_name,
    COUNT(*)                                                    AS total_employees,
    SUM(f.attrition_flag)                                       AS attrited_employees,
    ROUND(SUM(f.attrition_flag) * 100.0 / NULLIF(COUNT(*), 0), 2) AS attrition_rate_pct,
    ROUND(AVG(f.monthly_income_clean), 2)                       AS avg_monthly_income,
    CASE WHEN COUNT(*) < 5 THEN 1 ELSE 0 END                    AS small_sample_dept_flag,
    DENSE_RANK() OVER (
        ORDER BY SUM(f.attrition_flag) * 1.0 / NULLIF(COUNT(*), 0) DESC
    )                                                           AS attrition_risk_rank
FROM fact_employee_attrition f
JOIN dim_department d ON d.dept_id = f.dept_id
GROUP BY d.department_name
ORDER BY attrition_rate_pct DESC, total_employees DESC;

-- Q3. Attrition by Tenure Band (Missing Tenure isolated in 'Unknown')
SELECT
    f.tenure_band,
    COUNT(*)                                                    AS total_employees,
    SUM(f.attrition_flag)                                       AS attrited_employees,
    ROUND(SUM(f.attrition_flag) * 100.0 / NULLIF(COUNT(*), 0), 2) AS attrition_rate_pct,
    ROUND(AVG(f.monthly_income_clean), 2)                       AS avg_monthly_income
FROM fact_employee_attrition f
GROUP BY f.tenure_band
ORDER BY CASE f.tenure_band
    WHEN '0-1 Years'  THEN 1
    WHEN '2-5 Years'  THEN 2
    WHEN '6-10 Years' THEN 3
    WHEN '10+ Years'  THEN 4
    ELSE 5
END;

-- Q4. Attrition by Monthly Salary Band (with Outlier Count & Median Income)
SELECT
    f.salary_band,
    COUNT(*)                                                    AS total_employees,
    SUM(f.attrition_flag)                                       AS attrited_employees,
    ROUND(SUM(f.attrition_flag) * 100.0 / NULLIF(COUNT(*), 0), 2) AS attrition_rate_pct,
    ROUND(AVG(f.monthly_income_clean), 2)                       AS avg_clean_income,
    ROUND(MEDIAN(f.monthly_income_clean), 2)                    AS median_clean_income,
    SUM(f.salary_outlier_flag)                                  AS outlier_employees
FROM fact_employee_attrition f
GROUP BY f.salary_band
ORDER BY CASE f.salary_band
    WHEN 'Low (<3000)'           THEN 1
    WHEN 'Lower-Mid (3000-5999)' THEN 2
    WHEN 'Upper-Mid (6000-9999)' THEN 3
    WHEN 'High (10000+)'         THEN 4
    ELSE 5
END;

-- Q5. Department x Gender x OverTime Slicer Breakdown (for Power BI validation)
SELECT
    d.department_name,
    f.gender,
    f.overtime,
    COUNT(*)                                                    AS total_employees,
    SUM(f.attrition_flag)                                       AS attrited_employees,
    ROUND(SUM(f.attrition_flag) * 100.0 / NULLIF(COUNT(*), 0), 2) AS attrition_rate_pct
FROM fact_employee_attrition f
JOIN dim_department d ON d.dept_id = f.dept_id
GROUP BY d.department_name, f.gender, f.overtime
ORDER BY d.department_name, f.gender, f.overtime DESC;

-- Q6. High-Risk Job Roles (minimum 5 employees to filter statistical noise)
SELECT
    r.job_role,
    r.job_level,
    COUNT(*)                                                    AS total_employees,
    SUM(f.attrition_flag)                                       AS attrited_employees,
    ROUND(SUM(f.attrition_flag) * 100.0 / NULLIF(COUNT(*), 0), 2) AS attrition_rate_pct,
    ROUND(AVG(f.monthly_income_clean), 2)                       AS avg_monthly_income
FROM fact_employee_attrition f
JOIN dim_job_role r ON r.role_id = f.role_id
GROUP BY r.job_role, r.job_level
HAVING COUNT(*) >= 5
ORDER BY attrition_rate_pct DESC, attrited_employees DESC;

-- Q7. Manual Reconciliation Check: Verify Department Totals Match Global Total
WITH dept_totals AS (
    SELECT
        COUNT(*) AS dept_emp,
        SUM(attrition_flag) AS dept_left
    FROM fact_employee_attrition
    GROUP BY dept_id
)
SELECT
    SUM(dept_emp)  AS sum_dept_employees,
    SUM(dept_left) AS sum_dept_attrited,
    (SELECT COUNT(*) FROM fact_employee_attrition) AS global_employees,
    (SELECT SUM(attrition_flag) FROM fact_employee_attrition) AS global_attrited
FROM dept_totals;
