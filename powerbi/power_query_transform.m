// ============================================================================
// Power Query (M) Script for Power BI Desktop
// Connects directly to data/processed/employee_attrition_clean.csv
// (Update FilePath parameter to your local clone path before refreshing)
// ============================================================================
let
    FilePath = "C:\Users\Pratibha\Desktop\DAProject\project_10_employee_attrition\data\processed\employee_attrition_clean.csv",
    Source = Csv.Document(
        File.Contents(FilePath),
        [Delimiter=",", Columns=34, Encoding=65001, QuoteStyle=QuoteStyle.Csv]
    ),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    TypedTable = Table.TransformColumnTypes(PromotedHeaders, {
        {"EmployeeNumber", Int64.Type},
        {"Age", Int64.Type},
        {"AgeGroup", type text},
        {"Gender", type text},
        {"Department", type text},
        {"JobRole", type text},
        {"MaritalStatus", type text},
        {"BusinessTravel", type text},
        {"Education", Int64.Type},
        {"EducationField", type text},
        {"JobLevel", Int64.Type},
        {"JobSatisfaction", Int64.Type},
        {"EnvironmentSatisfaction", Int64.Type},
        {"WorkLifeBalance", Int64.Type},
        {"DistanceFromHome", Int64.Type},
        {"PercentSalaryHike", Int64.Type},
        {"TotalWorkingYears", Int64.Type},
        {"YearsAtCompany", Int64.Type},
        {"YearsInCurrentRole", Int64.Type},
        {"YearsSinceLastPromotion", Int64.Type},
        {"YearsWithCurrManager", Int64.Type},
        {"OverTime", type text},
        {"OverTimeFlag", Int64.Type},
        {"MonthlyIncomeRaw", type number},
        {"MonthlyIncomeClean", type number},
        {"Attrition", type text},
        {"AttritionFlag", Int64.Type},
        {"TenureBand", type text},
        {"SalaryBand", type text},
        {"TenureMissingFlag", Int64.Type},
        {"SalaryInvalidFlag", Int64.Type},
        {"SalaryOutlierFlag", Int64.Type},
        {"DeptHeadcount", Int64.Type},
        {"SmallSampleDeptFlag", Int64.Type}
    })
in
    TypedTable
