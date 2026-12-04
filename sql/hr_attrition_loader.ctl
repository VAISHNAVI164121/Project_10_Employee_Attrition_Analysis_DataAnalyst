-- ============================================================================
-- Project 10: Employee Attrition Analysis
-- File: hr_attrition_loader.ctl
-- Usage: sqlldr userid=hr_user/password@orcl control=sql/hr_attrition_loader.ctl log=hr_load.log
-- ============================================================================
OPTIONS (SKIP=1, ERRORS=50)
LOAD DATA
INFILE '../data/processed/employee_attrition_clean.csv'
TRUNCATE INTO TABLE stg_hr_attrition
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    employee_number,
    age,
    age_group,
    gender,
    department,
    job_role,
    marital_status,
    business_travel,
    education,
    education_field,
    job_level,
    job_satisfaction,
    environment_satisfaction,
    work_life_balance,
    distance_from_home,
    percent_salary_hike,
    total_working_years,
    years_at_company,
    years_in_current_role,
    years_since_last_promo,
    years_with_curr_manager,
    overtime,
    overtime_flag,
    monthly_income_raw,
    monthly_income_clean,
    attrition,
    attrition_flag,
    tenure_band,
    salary_band,
    tenure_missing_flag,
    salary_invalid_flag,
    salary_outlier_flag,
    dept_headcount,
    small_sample_dept_flag
)
