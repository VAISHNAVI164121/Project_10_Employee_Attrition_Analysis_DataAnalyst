-- ============================================================================
-- Project 10: Employee Attrition Analysis
-- File: 02_load_data.sql
-- Purpose: Idempotently populate dim_department, dim_job_role, and
--          fact_employee_attrition from stg_hr_attrition.
-- Prerequisite: Run SQL*Loader (hr_attrition_loader.ctl) or import CSV into
--               stg_hr_attrition via Oracle SQL Developer.
-- ============================================================================

-- 1. Load Department Dimension
MERGE INTO dim_department tgt
USING (
    SELECT DISTINCT TRIM(department) AS department_name
    FROM stg_hr_attrition
    WHERE department IS NOT NULL
) src
ON (tgt.department_name = src.department_name)
WHEN NOT MATCHED THEN
    INSERT (department_name)
    VALUES (src.department_name);

-- 2. Load Job Role Dimension
MERGE INTO dim_job_role tgt
USING (
    SELECT DISTINCT
        TRIM(job_role) AS job_role,
        NVL(job_level, 1) AS job_level
    FROM stg_hr_attrition
    WHERE job_role IS NOT NULL
) src
ON (tgt.job_role = src.job_role AND tgt.job_level = src.job_level)
WHEN NOT MATCHED THEN
    INSERT (job_role, job_level)
    VALUES (src.job_role, src.job_level);

-- 3. Load Fact Table (deduplicating staging rows if any exist)
MERGE INTO fact_employee_attrition tgt
USING (
    SELECT
        s.employee_number,
        d.dept_id,
        r.role_id,
        s.age,
        NVL(s.age_group, 'Unknown') AS age_group,
        INITCAP(TRIM(s.gender)) AS gender,
        s.marital_status,
        s.business_travel,
        s.education,
        s.education_field,
        s.job_satisfaction,
        s.environment_satisfaction,
        s.work_life_balance,
        s.distance_from_home,
        s.percent_salary_hike,
        s.total_working_years,
        CASE WHEN s.years_at_company < 0 THEN NULL ELSE s.years_at_company END AS years_at_company,
        CASE
            WHEN s.years_at_company IS NULL OR s.years_at_company < 0 THEN 'Unknown'
            WHEN s.years_at_company <= 1 THEN '0-1 Years'
            WHEN s.years_at_company <= 5 THEN '2-5 Years'
            WHEN s.years_at_company <= 10 THEN '6-10 Years'
            ELSE '10+ Years'
        END AS tenure_band,
        CASE WHEN s.years_at_company IS NULL OR s.years_at_company < 0 THEN 1 ELSE 0 END AS tenure_missing_flag,
        NVL(s.years_in_current_role, 0) AS years_in_current_role,
        NVL(s.years_since_last_promo, 0) AS years_since_last_promo,
        NVL(s.years_with_curr_manager, 0) AS years_with_curr_manager,
        INITCAP(TRIM(s.overtime)) AS overtime,
        CASE WHEN INITCAP(TRIM(s.overtime)) = 'Yes' THEN 1 ELSE 0 END AS overtime_flag,
        s.monthly_income_raw,
        s.monthly_income_clean,
        CASE
            WHEN s.monthly_income_clean < 3000 THEN 'Low (<3000)'
            WHEN s.monthly_income_clean < 6000 THEN 'Lower-Mid (3000-5999)'
            WHEN s.monthly_income_clean < 10000 THEN 'Upper-Mid (6000-9999)'
            ELSE 'High (10000+)'
        END AS salary_band,
        NVL(s.salary_invalid_flag, 0) AS salary_invalid_flag,
        NVL(s.salary_outlier_flag, 0) AS salary_outlier_flag,
        INITCAP(TRIM(s.attrition)) AS attrition,
        CASE WHEN INITCAP(TRIM(s.attrition)) = 'Yes' THEN 1 ELSE 0 END AS attrition_flag
    FROM (
        SELECT stg.*,
               ROW_NUMBER() OVER (PARTITION BY stg.employee_number ORDER BY stg.employee_number) AS rn
        FROM stg_hr_attrition stg
    ) s
    JOIN dim_department d ON d.department_name = TRIM(s.department)
    JOIN dim_job_role r ON r.job_role = TRIM(s.job_role) AND r.job_level = NVL(s.job_level, 1)
    WHERE s.rn = 1
) src
ON (tgt.employee_number = src.employee_number)
WHEN MATCHED THEN
    UPDATE SET
        tgt.dept_id = src.dept_id,
        tgt.role_id = src.role_id,
        tgt.years_at_company = src.years_at_company,
        tgt.tenure_band = src.tenure_band,
        tgt.tenure_missing_flag = src.tenure_missing_flag,
        tgt.monthly_income_clean = src.monthly_income_clean,
        tgt.salary_band = src.salary_band,
        tgt.attrition = src.attrition,
        tgt.attrition_flag = src.attrition_flag
WHEN NOT MATCHED THEN
    INSERT (
        employee_number, dept_id, role_id, age, age_group, gender, marital_status,
        business_travel, education_level, education_field, job_satisfaction,
        environment_satisfaction, work_life_balance, distance_from_home,
        percent_salary_hike, total_working_years, years_at_company, tenure_band,
        tenure_missing_flag, years_in_current_role, years_since_last_promo,
        years_with_curr_manager, overtime, overtime_flag, monthly_income_raw,
        monthly_income_clean, salary_band, salary_invalid_flag, salary_outlier_flag,
        attrition, attrition_flag
    )
    VALUES (
        src.employee_number, src.dept_id, src.role_id, src.age, src.age_group, src.gender,
        src.marital_status, src.business_travel, src.education, src.education_field,
        src.job_satisfaction, src.environment_satisfaction, src.work_life_balance,
        src.distance_from_home, src.percent_salary_hike, src.total_working_years,
        src.years_at_company, src.tenure_band, src.tenure_missing_flag,
        src.years_in_current_role, src.years_since_last_promo, src.years_with_curr_manager,
        src.overtime, src.overtime_flag, src.monthly_income_raw, src.monthly_income_clean,
        src.salary_band, src.salary_invalid_flag, src.salary_outlier_flag,
        src.attrition, src.attrition_flag
    );

COMMIT;

-- 4. Post-Load Reconciliation Check
SELECT
    (SELECT COUNT(*) FROM stg_hr_attrition) AS staging_rows,
    (SELECT COUNT(*) FROM fact_employee_attrition) AS fact_rows,
    (SELECT COUNT(*) FROM dim_department) AS dept_count,
    (SELECT COUNT(*) FROM dim_job_role) AS role_count
FROM dual;
