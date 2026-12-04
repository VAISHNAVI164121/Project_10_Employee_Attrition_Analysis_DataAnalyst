"""Generate a reproducible sample dataset matching the IBM HR Analytics schema.

This allows the entire Project 10 (Employee Attrition Analysis) pipeline to run
out of the box even before downloading the Kaggle CSV
(`WA_Fn-UseC_-HR-Employee-Attrition.csv`).
"""

from __future__ import annotations

import csv
import random
from pathlib import Path

IBM_COLUMNS = [
    "Age",
    "Attrition",
    "BusinessTravel",
    "DailyRate",
    "Department",
    "DistanceFromHome",
    "Education",
    "EducationField",
    "EmployeeCount",
    "EmployeeNumber",
    "EnvironmentSatisfaction",
    "Gender",
    "HourlyRate",
    "JobInvolvement",
    "JobLevel",
    "JobRole",
    "JobSatisfaction",
    "MaritalStatus",
    "MonthlyIncome",
    "MonthlyRate",
    "NumCompaniesWorked",
    "Over18",
    "OverTime",
    "PercentSalaryHike",
    "PerformanceRating",
    "RelationshipSatisfaction",
    "StandardHours",
    "StockOptionLevel",
    "TotalWorkingYears",
    "TrainingTimesLastYear",
    "WorkLifeBalance",
    "YearsAtCompany",
    "YearsInCurrentRole",
    "YearsSinceLastPromotion",
    "YearsWithCurrManager",
]

DEPT_ROLES = {
    "Sales": [
        ("Sales Executive", 2, (4800, 9500)),
        ("Sales Representative", 1, (2100, 4200)),
        ("Manager", 4, (13000, 19500)),
    ],
    "Research & Development": [
        ("Research Scientist", 2, (2800, 6200)),
        ("Laboratory Technician", 1, (2000, 4500)),
        ("Manufacturing Director", 3, (7500, 14000)),
        ("Healthcare Representative", 2, (5200, 9800)),
        ("Research Director", 4, (14000, 19800)),
    ],
    "Human Resources": [
        ("Human Resources", 1, (2300, 5500)),
        ("Manager", 4, (12500, 18500)),
    ],
}

DEPT_EDU_FIELDS = {
    "Sales": ["Marketing", "Life Sciences", "Other", "Technical Degree"],
    "Research & Development": ["Life Sciences", "Medical", "Technical Degree", "Other"],
    "Human Resources": ["Human Resources", "Life Sciences", "Other"],
}


def generate_dataset(output_path: Path, n_rows: int = 400, seed: int = 42) -> None:
    """Create a realistic IBM HR Attrition CSV including controlled data-quality test cases."""
    rng = random.Random(seed)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    rows: list[dict[str, object]] = []
    dept_choices = ["Research & Development", "Sales", "Human Resources"]
    dept_weights = [0.62, 0.32, 0.06]

    for idx in range(1, n_rows + 1):
        dept = rng.choices(dept_choices, weights=dept_weights, k=1)[0]
        role, base_level, (inc_lo, inc_hi) = rng.choice(DEPT_ROLES[dept])

        age = rng.randint(21, 59)
        max_work_years = max(1, age - 19)
        total_working_years = rng.randint(1, min(35, max_work_years))
        years_at_company = rng.randint(0, min(25, total_working_years))
        years_in_role = rng.randint(0, years_at_company)
        years_since_promo = rng.randint(0, years_at_company)
        years_with_mgr = rng.randint(0, years_at_company)

        overtime = rng.choices(["Yes", "No"], weights=[0.29, 0.71], k=1)[0]
        gender = rng.choices(["Male", "Female"], weights=[0.58, 0.42], k=1)[0]
        marital = rng.choices(["Married", "Single", "Divorced"], weights=[0.46, 0.32, 0.22], k=1)[0]
        travel = rng.choices(
            ["Travel_Rarely", "Travel_Frequently", "Non-Travel"],
            weights=[0.70, 0.19, 0.11],
            k=1,
        )[0]

        monthly_income = rng.randint(inc_lo, inc_hi)
        job_satisfaction = rng.randint(1, 4)
        env_satisfaction = rng.randint(1, 4)
        wlb = rng.randint(1, 4)
        distance = rng.randint(1, 29)

        # Realistic attrition probability drivers:
        # 1) OverTime == Yes, 2) Early tenure (<= 2 yrs), 3) Sales / Lab Tech, 4) Lower income & satisfaction
        p_attrit = 0.06
        if overtime == "Yes":
            p_attrit += 0.16
        if years_at_company <= 2:
            p_attrit += 0.14
        elif years_at_company >= 10:
            p_attrit -= 0.03
        if dept == "Sales":
            p_attrit += 0.06
        elif dept == "Human Resources":
            p_attrit += 0.04
        if monthly_income < 3500:
            p_attrit += 0.09
        if job_satisfaction == 1:
            p_attrit += 0.07
        if travel == "Travel_Frequently":
            p_attrit += 0.05
        if marital == "Single":
            p_attrit += 0.04

        p_attrit = max(0.02, min(0.75, p_attrit))
        attrition = "Yes" if rng.random() < p_attrit else "No"

        rows.append(
            {
                "Age": age,
                "Attrition": attrition,
                "BusinessTravel": travel,
                "DailyRate": rng.randint(105, 1499),
                "Department": dept,
                "DistanceFromHome": distance,
                "Education": rng.randint(1, 5),
                "EducationField": rng.choice(DEPT_EDU_FIELDS[dept]),
                "EmployeeCount": 1,
                "EmployeeNumber": 1000 + idx,
                "EnvironmentSatisfaction": env_satisfaction,
                "Gender": gender,
                "HourlyRate": rng.randint(30, 100),
                "JobInvolvement": rng.randint(1, 4),
                "JobLevel": base_level,
                "JobRole": role,
                "JobSatisfaction": job_satisfaction,
                "MaritalStatus": marital,
                "MonthlyIncome": monthly_income,
                "MonthlyRate": rng.randint(2100, 26999),
                "NumCompaniesWorked": rng.randint(0, 9),
                "Over18": "Y",
                "OverTime": overtime,
                "PercentSalaryHike": rng.randint(11, 25),
                "PerformanceRating": rng.choices([3, 4], weights=[0.85, 0.15], k=1)[0],
                "RelationshipSatisfaction": rng.randint(1, 4),
                "StandardHours": 80,
                "StockOptionLevel": rng.randint(0, 3),
                "TotalWorkingYears": total_working_years,
                "TrainingTimesLastYear": rng.randint(0, 6),
                "WorkLifeBalance": wlb,
                "YearsAtCompany": years_at_company,
                "YearsInCurrentRole": years_in_role,
                "YearsSinceLastPromotion": years_since_promo,
                "YearsWithCurrManager": years_with_mgr,
            }
        )

    # Inject controlled test cases matching Project 10 Key Test Cases:
    # 1) Missing tenure (YearsAtCompany blank / invalid)
    rows[4]["YearsAtCompany"] = ""
    rows[19]["YearsAtCompany"] = "NA"
    # 2) Salary outliers (extreme high and negative/invalid salary)
    rows[11]["MonthlyIncome"] = 95000
    rows[27]["MonthlyIncome"] = -1500
    # 3) Duplicate EmployeeNumber to verify deduplication check
    rows.append(dict(rows[0]))
    # 4) Single-employee department edge case ("Legal & Compliance" with 1 employee)
    single_emp = dict(rows[2])
    single_emp["EmployeeNumber"] = 9999
    single_emp["Department"] = "Legal & Compliance"
    single_emp["JobRole"] = "Compliance Officer"
    single_emp["Attrition"] = "Yes"
    single_emp["YearsAtCompany"] = 3
    single_emp["MonthlyIncome"] = 7800
    rows.append(single_emp)

    with output_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=IBM_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    out = Path(__file__).resolve().parent / "raw" / "ibm_hr_attrition_sample.csv"
    generate_dataset(out)
    print(f"Generated sample dataset at {out}")
