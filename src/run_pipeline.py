"""End-to-end runner for Project 10: Employee Attrition Analysis."""

from __future__ import annotations

from pathlib import Path

from src.charts import generate_all_charts, generate_html_dashboard_preview
from src.cleaning import clean_hr_data, resolve_input_csv
from src.eda import load_clean_rows, run_eda


def main() -> None:
    project_root = Path(__file__).resolve().parent.parent
    raw_csv = resolve_input_csv(project_root)
    clean_csv = project_root / "data" / "processed" / "employee_attrition_clean.csv"
    dq_md = project_root / "reports" / "data_quality_report.md"
    dq_json = project_root / "reports" / "data_quality_metrics.json"
    eda_json = project_root / "reports" / "eda_summary.json"
    insights_md = project_root / "reports" / "insights_summary.md"
    charts_dir = project_root / "reports" / "charts"
    preview_html = project_root / "reports" / "dashboard_preview.html"

    _, dq_metrics = clean_hr_data(raw_csv, clean_csv, dq_md, dq_json)
    summary = run_eda(clean_csv, eda_json, insights_md)
    clean_rows = load_clean_rows(clean_csv)
    chart_paths = generate_all_charts(summary, charts_dir)
    generate_html_dashboard_preview(clean_rows, preview_html)

    print(f"Input dataset: {raw_csv}")
    print(f"Cleaned rows: {dq_metrics.clean_row_count} (from {dq_metrics.raw_row_count} raw rows)")
    print(f"Overall attrition rate: {summary['kpis']['attrition_rate_pct']}% (verified={summary['manual_verification']['verified']})")
    print(f"Generated {len(chart_paths)} charts in {charts_dir}")
    print(f"Interactive dashboard preview: {preview_html}")


if __name__ == "__main__":
    main()
