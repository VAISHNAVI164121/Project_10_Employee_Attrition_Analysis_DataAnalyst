# Star-Schema Data Model — Employee Attrition Analysis

The Oracle SQL warehouse (`sql/01_ddl_schema.sql`) and Power BI semantic model use a star schema centered on `fact_employee_attrition`.

```mermaid
erDiagram
    DIM_DEPARTMENT ||--o{ FACT_EMPLOYEE_ATTRITION : "dept_id"
    DIM_JOB_ROLE ||--o{ FACT_EMPLOYEE_ATTRITION : "role_id"

    DIM_DEPARTMENT {
        NUMBER dept_id PK
        VARCHAR2 department_name UK
    }

    DIM_JOB_ROLE {
        NUMBER role_id PK
        VARCHAR2 job_role
        NUMBER job_level
    }

    FACT_EMPLOYEE_ATTRITION {
        NUMBER employee_number PK
        NUMBER dept_id FK
        NUMBER role_id FK
        NUMBER age
        VARCHAR2 age_group
        VARCHAR2 gender
        VARCHAR2 marital_status
        NUMBER years_at_company
        VARCHAR2 tenure_band
        NUMBER tenure_missing_flag
        VARCHAR2 overtime
        NUMBER overtime_flag
        NUMBER monthly_income_raw
        NUMBER monthly_income_clean
        VARCHAR2 salary_band
        NUMBER salary_invalid_flag
        NUMBER salary_outlier_flag
        VARCHAR2 attrition
        NUMBER attrition_flag
    }
```

## Drill-Down Hierarchy in Power BI
1. **Organization Hierarchy:** `dim_department[department_name]` → `dim_job_role[job_role]` → `fact_employee_attrition[employee_number]`
2. **Compensation & Tenure Slicers:** `department_name`, `gender`, `tenure_band`, `salary_band`, `overtime`
