-- ============================================================================
-- Project 10: Employee Attrition Analysis
-- File: 04_views.sql
-- Purpose: Reusable Oracle SQL Views for Power BI & Executive Reporting
-- ============================================================================

CREATE OR REPLACE VIEW vw_attrition_by_department AS
SELECT
    d.dept_id,
    d.department_name,
    COUNT(*)                                                    AS total_employees,
    SUM(f.attrition_flag)                                       AS attrited_employees,
    COUNT(*) - SUM(f.attrition_flag)                            AS retained_employees,
    ROUND(SUM(f.attrition_flag) * 100.0 / NULLIF(COUNT(*), 0), 2) AS attrition_rate_pct,
    ROUND(AVG(f.monthly_income_clean), 2)                       AS avg_monthly_income,
    CASE WHEN COUNT(*) < 5 THEN 1 ELSE 0 END                    AS small_sample_dept_flag
FROM fact_employee_attrition f
JOIN dim_department d ON d.dept_id = f.dept_id
GROUP BY d.dept_id, d.department_name;

CREATE OR REPLACE VIEW vw_attrition_by_tenure_band AS
SELECT
    f.tenure_band,
    CASE f.tenure_band
        WHEN '0-1 Years'  THEN 1
        WHEN '2-5 Years'  THEN 2
        WHEN '6-10 Years' THEN 3
        WHEN '10+ Years'  THEN 4
        ELSE 5
    END                                                         AS tenure_sort_order,
    COUNT(*)                                                    AS total_employees,
    SUM(f.attrition_flag)                                       AS attrited_employees,
    ROUND(SUM(f.attrition_flag) * 100.0 / NULLIF(COUNT(*), 0), 2) AS attrition_rate_pct,
    ROUND(AVG(f.monthly_income_clean), 2)                       AS avg_monthly_income
FROM fact_employee_attrition f
GROUP BY f.tenure_band;

CREATE OR REPLACE VIEW vw_attrition_by_salary_band AS
SELECT
    f.salary_band,
    CASE f.salary_band
        WHEN 'Low (<3000)'           THEN 1
        WHEN 'Lower-Mid (3000-5999)' THEN 2
        WHEN 'Upper-Mid (6000-9999)' THEN 3
        WHEN 'High (10000+)'         THEN 4
        ELSE 5
    END                                                         AS salary_sort_order,
    COUNT(*)                                                    AS total_employees,
    SUM(f.attrition_flag)                                       AS attrited_employees,
    ROUND(SUM(f.attrition_flag) * 100.0 / NULLIF(COUNT(*), 0), 2) AS attrition_rate_pct,
    ROUND(AVG(f.monthly_income_clean), 2)                       AS avg_monthly_income,
    SUM(f.salary_outlier_flag)                                  AS salary_outlier_count
FROM fact_employee_attrition f
GROUP BY f.salary_band;

CREATE OR REPLACE VIEW vw_powerbi_employee_star AS
SELECT
    f.employee_number,
    d.department_name,
    r.job_role,
    r.job_level,
    f.age,
    f.age_group,
    f.gender,
    f.marital_status,
    f.business_travel,
    f.education_level,
    f.education_field,
    f.job_satisfaction,
    f.environment_satisfaction,
    f.work_life_balance,
    f.distance_from_home,
    f.percent_salary_hike,
    f.total_working_years,
    f.years_at_company,
    f.tenure_band,
    f.tenure_missing_flag,
    f.overtime,
    f.overtime_flag,
    f.monthly_income_raw,
    f.monthly_income_clean,
    f.salary_band,
    f.salary_invalid_flag,
    f.salary_outlier_flag,
    f.attrition,
    f.attrition_flag,
    COUNT(*) OVER (PARTITION BY d.dept_id)                      AS dept_headcount,
    CASE WHEN COUNT(*) OVER (PARTITION BY d.dept_id) < 5 THEN 1 ELSE 0 END AS small_sample_dept_flag
FROM fact_employee_attrition f
JOIN dim_department d ON d.dept_id = f.dept_id
JOIN dim_job_role r ON r.role_id = f.role_id;
