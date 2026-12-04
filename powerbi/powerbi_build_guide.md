# Power BI Dashboard Build Guide (.pbix)

> Note: Power BI `.pbix` files are proprietary binary archives created by **Power BI Desktop**. Follow the steps below (or inspect the interactive HTML replica at `reports/dashboard_preview.html`) to assemble and save `powerbi/Employee_Attrition_Dashboard.pbix`.

## 1. Data Connection (Choose Either Option)
- **Option A — Oracle Database (Recommended for Production):**
  1. Open **Power BI Desktop** → **Get Data** → **Oracle database**.
  2. Connect to your Oracle instance and select `VW_POWERBI_EMPLOYEE_STAR` (created by `sql/04_views.sql`).
- **Option B — Cleaned CSV via Power Query M:**
  1. **Get Data** → **Blank Query** → **Advanced Editor**.
  2. Paste the contents of `powerbi/power_query_transform.m`, rename the query to `vw_powerbi_employee_star`, and click **Close & Apply**.

## 2. Add DAX Measures
In **Model View** or **Report View**, create a dedicated `_Measures` table (or attach to `vw_powerbi_employee_star`) and add all measures from `powerbi/dax_measures.dax`. Format `[Attrition Rate %]` and `[OverTime Employee Share %]` as Percentage (2 decimals) and `[Avg Monthly Income]` as Currency.

## 3. Page 1 — Executive Attrition Overview
- **Top Slicers (Required by Acceptance Criteria):**
  1. `Department` (Dropdown / Tile slicer)
  2. `Gender` (Tile slicer)
  3. *(Optional)* `OverTime` and `TenureBand`
- **KPI Cards (Top Row):**
  - `Total Employees` | `Attrited Employees` | `Attrition Rate %` | `Avg Monthly Income` | `Avg Tenure (Years)`
- **Visuals (Middle & Bottom):**
  1. **Clustered Bar Chart — Attrition Rate % by Department** (Enable drill-down hierarchy: `Department` → `JobRole`; add `Small Sample Dept Warning` to Tooltip).
  2. **Column Chart — Attrition Rate % by Tenure Band** (Sort by `TenureSortOrder` ascending: `0-1 Years`, `2-5 Years`, `6-10 Years`, `10+ Years`, `Unknown`).
  3. **Column Chart — Attrition Rate % by Salary Band** (`Low (<3000)` to `High (10000+)`).
  4. **Stacked/Clustered Bar — Attrition Rate % by OverTime & Gender**.

## 4. Page 2 — Data Quality & Drill-Through Details
- Cards for `Missing Tenure Rows` and `Salary Outlier Rows`.
- Table visual listing `EmployeeNumber`, `Department`, `JobRole`, `YearsAtCompany`, `MonthlyIncomeRaw`, `MonthlyIncomeClean`, `TenureMissingFlag`, `SalaryOutlierFlag`, `SmallSampleDeptFlag`, and `Attrition`.
- Save the workbook as `powerbi/Employee_Attrition_Dashboard.pbix`.
