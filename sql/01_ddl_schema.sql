-- ============================================================================
-- Project 10: Employee Attrition Analysis
-- File: 01_ddl_schema.sql
-- Target RDBMS: Oracle Database 19c / 21c / 23ai
-- Purpose: Create staging table and Star-Schema dimensions + fact table
-- ============================================================================

-- Clean up existing objects (safe re-run)
BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE fact_employee_attrition CASCADE CONSTRAINTS';
EXCEPTION WHEN OTHERS THEN IF SQLCODE != -942 THEN RAISE; END IF;
END;
/
BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE dim_department CASCADE CONSTRAINTS';
EXCEPTION WHEN OTHERS THEN IF SQLCODE != -942 THEN RAISE; END IF;
END;
/
BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE dim_job_role CASCADE CONSTRAINTS';
EXCEPTION WHEN OTHERS THEN IF SQLCODE != -942 THEN RAISE; END IF;
END;
/
BEGIN
    EXECUTE IMMEDIATE 'DROP TABLE stg_hr_attrition CASCADE CONSTRAINTS';
EXCEPTION WHEN OTHERS THEN IF SQLCODE != -942 THEN RAISE; END IF;
END;
/

-- 1. Staging table matching data/processed/employee_attrition_clean.csv
CREATE TABLE stg_hr_attrition (
    employee_number           NUMBER(10)     NOT NULL,
    age                       NUMBER(3),
    age_group                 VARCHAR2(20),
    gender                    VARCHAR2(20),
    department                VARCHAR2(80)   NOT NULL,
    job_role                  VARCHAR2(80)   NOT NULL,
    marital_status            VARCHAR2(30),
    business_travel           VARCHAR2(40),
    education                 NUMBER(2),
    education_field           VARCHAR2(60),
    job_level                 NUMBER(2),
    job_satisfaction          NUMBER(2),
    environment_satisfaction  NUMBER(2),
    work_life_balance         NUMBER(2),
    distance_from_home        NUMBER(4),
    percent_salary_hike       NUMBER(3),
    total_working_years       NUMBER(3),
    years_at_company          NUMBER(3),     -- Nullable for Missing Tenure test case
    years_in_current_role     NUMBER(3),
    years_since_last_promo    NUMBER(3),
    years_with_curr_manager   NUMBER(3),
    overtime                  VARCHAR2(10),
    overtime_flag             NUMBER(1),
    monthly_income_raw        NUMBER(12,2),
    monthly_income_clean      NUMBER(12,2)  NOT NULL,
    attrition                 VARCHAR2(5)   NOT NULL,
    attrition_flag            NUMBER(1)     NOT NULL,
    tenure_band               VARCHAR2(20)  NOT NULL,
    salary_band               VARCHAR2(30)  NOT NULL,
    tenure_missing_flag       NUMBER(1)     DEFAULT 0 NOT NULL,
    salary_invalid_flag       NUMBER(1)     DEFAULT 0 NOT NULL,
    salary_outlier_flag       NUMBER(1)     DEFAULT 0 NOT NULL,
    dept_headcount            NUMBER(6),
    small_sample_dept_flag    NUMBER(1)     DEFAULT 0 NOT NULL
);

-- 2. Dimension: Department
CREATE TABLE dim_department (
    dept_id          NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    department_name  VARCHAR2(80) NOT NULL UNIQUE
);

-- 3. Dimension: Job Role
CREATE TABLE dim_job_role (
    role_id          NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    job_role         VARCHAR2(80) NOT NULL,
    job_level        NUMBER(2)    DEFAULT 1 NOT NULL,
    CONSTRAINT uq_job_role_level UNIQUE (job_role, job_level)
);

-- 4. Fact Table: Employee Attrition
CREATE TABLE fact_employee_attrition (
    employee_number           NUMBER(10)    PRIMARY KEY,
    dept_id                   NUMBER        NOT NULL REFERENCES dim_department(dept_id),
    role_id                   NUMBER        NOT NULL REFERENCES dim_job_role(role_id),
    age                       NUMBER(3),
    age_group                 VARCHAR2(20)  NOT NULL,
    gender                    VARCHAR2(20)  NOT NULL,
    marital_status            VARCHAR2(30),
    business_travel           VARCHAR2(40),
    education_level           NUMBER(2),
    education_field           VARCHAR2(60),
    job_satisfaction          NUMBER(2),
    environment_satisfaction  NUMBER(2),
    work_life_balance         NUMBER(2),
    distance_from_home        NUMBER(4),
    percent_salary_hike       NUMBER(3),
    total_working_years       NUMBER(3),
    years_at_company          NUMBER(3),
    tenure_band               VARCHAR2(20)  NOT NULL,
    tenure_missing_flag       NUMBER(1)     NOT NULL CHECK (tenure_missing_flag IN (0, 1)),
    years_in_current_role     NUMBER(3),
    years_since_last_promo    NUMBER(3),
    years_with_curr_manager   NUMBER(3),
    overtime                  VARCHAR2(10)  NOT NULL CHECK (overtime IN ('Yes', 'No')),
    overtime_flag             NUMBER(1)     NOT NULL CHECK (overtime_flag IN (0, 1)),
    monthly_income_raw        NUMBER(12,2),
    monthly_income_clean      NUMBER(12,2)  NOT NULL CHECK (monthly_income_clean > 0),
    salary_band               VARCHAR2(30)  NOT NULL,
    salary_invalid_flag       NUMBER(1)     NOT NULL CHECK (salary_invalid_flag IN (0, 1)),
    salary_outlier_flag       NUMBER(1)     NOT NULL CHECK (salary_outlier_flag IN (0, 1)),
    attrition                 VARCHAR2(5)   NOT NULL CHECK (attrition IN ('Yes', 'No')),
    attrition_flag            NUMBER(1)     NOT NULL CHECK (attrition_flag IN (0, 1))
);

-- Analytical Indexes
CREATE INDEX idx_fact_dept     ON fact_employee_attrition (dept_id);
CREATE INDEX idx_fact_tenure   ON fact_employee_attrition (tenure_band);
CREATE INDEX idx_fact_salary   ON fact_employee_attrition (salary_band);
CREATE INDEX idx_fact_gender   ON fact_employee_attrition (gender, overtime_flag);
