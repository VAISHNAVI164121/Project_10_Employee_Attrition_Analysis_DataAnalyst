"""Unit and SQL-parity verification tests for Project 10: Employee Attrition Analysis."""

from __future__ import annotations

import csv
import sqlite3
import tempfile
import unittest
from pathlib import Path

from src.cleaning import clean_hr_data, resolve_input_csv
from src.eda import load_clean_rows, run_eda, verify_attrition_rates_manually


PROJECT_ROOT = Path(__file__).resolve().parent.parent


class AttritionPipelineTests(unittest.TestCase):
    """Verify key test cases: missing tenure, salary outliers, single-employee depts, and rate accuracy."""

    def _write_csv(self, path: Path, rows: list[dict[str, object]]) -> None:
        fieldnames = [
            "EmployeeNumber",
            "Age",
            "Gender",
            "Department",
            "JobRole",
            "Attrition",
            "MonthlyIncome",
            "YearsAtCompany",
            "OverTime",
            "JobLevel",
            "JobSatisfaction",
            "WorkLifeBalance",
        ]
        with path.open("w", encoding="utf-8", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)

    def test_key_edge_cases_and_manual_verification(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            raw_csv = tmp_dir / "raw.csv"
            clean_csv = tmp_dir / "clean.csv"

            sample_rows = [
                # Standard Sales rows
                {"EmployeeNumber": 1, "Age": 28, "Gender": "Male", "Department": "Sales", "JobRole": "Sales Executive", "Attrition": "Yes", "MonthlyIncome": 2500, "YearsAtCompany": 1, "OverTime": "Yes", "JobLevel": 1, "JobSatisfaction": 2, "WorkLifeBalance": 2},
                {"EmployeeNumber": 2, "Age": 35, "Gender": "Female", "Department": "Sales", "JobRole": "Sales Executive", "Attrition": "No", "MonthlyIncome": 5200, "YearsAtCompany": 4, "OverTime": "No", "JobLevel": 2, "JobSatisfaction": 3, "WorkLifeBalance": 3},
                {"EmployeeNumber": 3, "Age": 42, "Gender": "Male", "Department": "Sales", "JobRole": "Manager", "Attrition": "No", "MonthlyIncome": 9000, "YearsAtCompany": 8, "OverTime": "No", "JobLevel": 3, "JobSatisfaction": 4, "WorkLifeBalance": 3},
                {"EmployeeNumber": 4, "Age": 31, "Gender": "Female", "Department": "Sales", "JobRole": "Sales Representative", "Attrition": "Yes", "MonthlyIncome": -500, "YearsAtCompany": "", "OverTime": "Yes", "JobLevel": 1, "JobSatisfaction": 1, "WorkLifeBalance": 2},
                {"EmployeeNumber": 5, "Age": 50, "Gender": "Male", "Department": "Sales", "JobRole": "Manager", "Attrition": "No", "MonthlyIncome": 85000, "YearsAtCompany": 15, "OverTime": "No", "JobLevel": 4, "JobSatisfaction": 4, "WorkLifeBalance": 4},
                # Duplicate EmployeeNumber = 1 (should be removed)
                {"EmployeeNumber": 1, "Age": 28, "Gender": "Male", "Department": "Sales", "JobRole": "Sales Executive", "Attrition": "Yes", "MonthlyIncome": 2500, "YearsAtCompany": 1, "OverTime": "Yes", "JobLevel": 1, "JobSatisfaction": 2, "WorkLifeBalance": 2},
                # Single-employee department edge case
                {"EmployeeNumber": 99, "Age": 39, "Gender": "Female", "Department": "Legal", "JobRole": "Legal Counsel", "Attrition": "Yes", "MonthlyIncome": 7000, "YearsAtCompany": "NA", "OverTime": "No", "JobLevel": 3, "JobSatisfaction": 3, "WorkLifeBalance": 3},
            ]
            self._write_csv(raw_csv, sample_rows)

            cleaned, dq = clean_hr_data(raw_csv, clean_csv)

            # 1. Duplicate removed
            self.assertEqual(dq.raw_row_count, 7)
            self.assertEqual(dq.duplicate_employee_rows_removed, 1)
            self.assertEqual(dq.clean_row_count, 6)

            # 2. Missing tenure handled properly
            self.assertEqual(dq.missing_or_invalid_tenure_count, 2)
            unknown_tenure_rows = [r for r in cleaned if r["TenureBand"] == "Unknown"]
            self.assertEqual(len(unknown_tenure_rows), 2)
            self.assertTrue(all(r["TenureMissingFlag"] == 1 for r in unknown_tenure_rows))

            # 3. Negative salary fixed & IQR outlier flagged
            self.assertEqual(dq.negative_or_zero_salary_fixed, 1)
            self.assertEqual(dq.iqr_salary_outliers_flagged, 1)
            emp4 = next(r for r in cleaned if r["EmployeeNumber"] == 4)
            self.assertEqual(emp4["SalaryInvalidFlag"], 1)
            self.assertGreater(emp4["MonthlyIncomeClean"], 0)
            emp5 = next(r for r in cleaned if r["EmployeeNumber"] == 5)
            self.assertEqual(emp5["SalaryOutlierFlag"], 1)
            self.assertLess(emp5["MonthlyIncomeClean"], 85000)

            # 4. Single-employee department flagged
            self.assertEqual(dq.single_employee_departments, ["Legal"])
            legal_row = next(r for r in cleaned if r["Department"] == "Legal")
            self.assertEqual(legal_row["SmallSampleDeptFlag"], 1)
            self.assertEqual(legal_row["DeptHeadcount"], 1)

            # 5. EDA & Manual Verification pass
            summary = run_eda(clean_csv)
            self.assertTrue(summary["manual_verification"]["verified"])
            self.assertEqual(summary["kpis"]["total_employees"], 6)
            self.assertEqual(summary["kpis"]["attrited_employees"], 3)
            self.assertEqual(summary["kpis"]["attrition_rate_pct"], 50.0)

    def test_sample_dataset_pipeline_and_sql_parity(self) -> None:
        """Verify Python EDA aggregations match SQL GROUP BY calculations on the project dataset."""
        raw_csv = resolve_input_csv(PROJECT_ROOT)
        clean_csv = PROJECT_ROOT / "data" / "processed" / "employee_attrition_clean.csv"
        summary = run_eda(clean_csv)
        verify_result = verify_attrition_rates_manually(load_clean_rows(clean_csv), summary)
        self.assertTrue(verify_result["verified"])
        self.assertTrue(raw_csv.exists())

        # Load cleaned CSV into SQLite to cross-verify SQL aggregation formulas
        conn = sqlite3.connect(":memory:")
        conn.execute(
            """
            CREATE TABLE fact_employee_attrition (
                employee_number INTEGER PRIMARY KEY,
                department TEXT,
                tenure_band TEXT,
                salary_band TEXT,
                attrition_flag INTEGER
            )
            """
        )
        with clean_csv.open("r", encoding="utf-8", newline="") as fh:
            for row in csv.DictReader(fh):
                conn.execute(
                    "INSERT INTO fact_employee_attrition VALUES (?, ?, ?, ?, ?)",
                    (
                        int(row["EmployeeNumber"]),
                        row["Department"],
                        row["TenureBand"],
                        row["SalaryBand"],
                        int(row["AttritionFlag"]),
                    ),
                )

        sql_depts = conn.execute(
            """
            SELECT department,
                   COUNT(*) AS total_emp,
                   SUM(attrition_flag) AS attrited_emp,
                   ROUND(SUM(attrition_flag) * 100.0 / COUNT(*), 2) AS rate_pct
            FROM fact_employee_attrition
            GROUP BY department
            """
        ).fetchall()
        py_depts = {d["group"]: d for d in summary["by_department"]}
        for dept, tot, left, rate in sql_depts:
            self.assertEqual(tot, py_depts[dept]["total_employees"])
            self.assertEqual(left, py_depts[dept]["attrited_employees"])
            self.assertAlmostEqual(rate, py_depts[dept]["attrition_rate_pct"], places=2)

        sql_tenure = conn.execute(
            """
            SELECT tenure_band,
                   COUNT(*) AS total_emp,
                   SUM(attrition_flag) AS attrited_emp,
                   ROUND(SUM(attrition_flag) * 100.0 / COUNT(*), 2) AS rate_pct
            FROM fact_employee_attrition
            GROUP BY tenure_band
            """
        ).fetchall()
        py_tenure = {t["group"]: t for t in summary["by_tenure_band"]}
        for band, tot, left, rate in sql_tenure:
            self.assertEqual(tot, py_tenure[band]["total_employees"])
            self.assertEqual(left, py_tenure[band]["attrited_employees"])
            self.assertAlmostEqual(rate, py_tenure[band]["attrition_rate_pct"], places=2)
        conn.close()


if __name__ == "__main__":
    unittest.main()
