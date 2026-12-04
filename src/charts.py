"""Generate dependency-free SVG charts and an interactive HTML dashboard preview."""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any


def _render_horizontal_bar_svg(
    title: str,
    subtitle: str,
    items: list[dict[str, Any]],
    output_path: Path,
    accent_color: str = "#2563eb",
    highlight_color: str = "#dc2626",
) -> None:
    """Render a clean publication-style horizontal bar chart as SVG."""
    width = 820
    margin_top = 84
    margin_left = 210
    margin_right = 150
    row_h = 46
    height = margin_top + max(len(items), 1) * row_h + 45
    plot_w = width - margin_left - margin_right
    max_val = max((item["attrition_rate_pct"] for item in items), default=10.0)
    max_val = max(max_val, 10.0)

    bars: list[str] = []
    for idx, item in enumerate(items):
        y = margin_top + idx * row_h
        rate = float(item["attrition_rate_pct"])
        bar_w = (rate / max_val) * plot_w
        is_warn = item.get("small_sample_flag", 0) == 1
        is_high = rate >= 25.0 and not is_warn
        fill = "#d97706" if is_warn else (highlight_color if is_high else accent_color)
        label = html.escape(str(item["group"]))
        note = f"{rate:.1f}% ({item['attrited_employees']}/{item['total_employees']})"
        if is_warn:
            note += " [Small N]"

        bars.append(
            f'<text x="{margin_left - 12}" y="{y + 21}" text-anchor="end" font-size="13" fill="#1e293b" font-weight="600">{label}</text>'
            f'<rect x="{margin_left}" y="{y + 4}" width="{plot_w}" height="26" rx="4" fill="#f1f5f9"/>'
            f'<rect x="{margin_left}" y="{y + 4}" width="{bar_w:.1f}" height="26" rx="4" fill="{fill}"/>'
            f'<text x="{margin_left + bar_w + 8:.1f}" y="{y + 21}" font-size="12" fill="#0f172a" font-weight="600">{html.escape(note)}</text>'
        )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" style="font-family: 'Segoe UI', Arial, sans-serif; background: #ffffff;">
  <rect width="{width}" height="{height}" fill="#ffffff"/>
  <text x="24" y="34" font-size="18" font-weight="700" fill="#0f172a">{html.escape(title)}</text>
  <text x="24" y="56" font-size="12" fill="#475569">{html.escape(subtitle)}</text>
  <line x1="{margin_left}" y1="{margin_top - 10}" x2="{margin_left}" y2="{height - 25}" stroke="#cbd5e1" stroke-width="1"/>
  {''.join(bars)}
</svg>
"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(svg, encoding="utf-8")


def generate_all_charts(eda_summary: dict[str, Any], charts_dir: Path) -> list[Path]:
    """Generate the 4 core analytical charts required by Project 10 acceptance criteria."""
    outputs = [
        (
            "01_attrition_by_department.svg",
            "Employee Attrition Rate by Department",
            "Amber bars indicate SmallSampleDeptFlag = 1 (headcount < 5, including single-employee departments)",
            eda_summary["by_department"],
            "#2563eb",
        ),
        (
            "02_attrition_by_tenure.svg",
            "Employee Attrition Rate by Tenure Band",
            "Missing tenure records are isolated in 'Unknown' rather than distorting active tenure bands",
            eda_summary["by_tenure_band"],
            "#0284c7",
        ),
        (
            "03_attrition_by_salary_band.svg",
            "Employee Attrition Rate by Monthly Salary Band",
            "Computed using cleaned MonthlyIncome (negative/invalid fixed; IQR outliers winsorized)",
            eda_summary["by_salary_band"],
            "#0d9488",
        ),
    ]

    overtime_gender = [
        {**item, "group": f"OverTime: {item['group']}"}
        for item in eda_summary["by_overtime"]
    ] + [
        {**item, "group": f"Gender: {item['group']}"}
        for item in eda_summary["by_gender"]
    ]
    outputs.append(
        (
            "04_attrition_by_overtime_gender.svg",
            "Attrition Rate by OverTime Status and Gender",
            "Supports Power BI Gender slicer and OverTime driver analysis",
            overtime_gender,
            "#4f46e5",
        )
    )

    generated: list[Path] = []
    for filename, title, subtitle, items, color in outputs:
        out_path = charts_dir / filename
        _render_horizontal_bar_svg(title, subtitle, items, out_path, accent_color=color)
        generated.append(out_path)
    return generated


def generate_html_dashboard_preview(
    clean_rows: list[dict[str, Any]],
    output_html: Path,
) -> None:
    """Create an interactive HTML preview with Department & Gender slicers mirroring Power BI."""
    compact_rows = [
        {
            "d": r["Department"],
            "g": r["Gender"],
            "t": r["TenureBand"],
            "s": r["SalaryBand"],
            "o": r["OverTime"],
            "a": r["AttritionFlag"],
            "inc": r["MonthlyIncomeClean"],
            "ten": r["YearsAtCompany"],
        }
        for r in clean_rows
    ]
    depts = sorted({r["d"] for r in compact_rows})
    genders = sorted({r["g"] for r in compact_rows})

    dept_options = "\n".join(f'<option value="{html.escape(d)}">{html.escape(d)}</option>' for d in depts)
    gender_options = "\n".join(f'<option value="{html.escape(g)}">{html.escape(g)}</option>' for g in genders)

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Employee Attrition HR Dashboard Preview (Project 10)</title>
  <style>
    body {{ font-family: 'Segoe UI', system-ui, sans-serif; margin: 0; background: #f8fafc; color: #0f172a; }}
    .wrap {{ max-width: 1120px; margin: 24px auto; padding: 0 20px; }}
    header {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 16px; margin-bottom: 20px; }}
    h1 {{ margin: 0; font-size: 22px; }}
    .slicers {{ display: flex; gap: 12px; flex-wrap: wrap; }}
    select {{ padding: 8px 12px; border: 1px solid #cbd5e1; border-radius: 8px; background: #fff; font-size: 14px; }}
    .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 14px; margin-bottom: 20px; }}
    .card {{ background: #fff; border: 1px solid #e2e8f0; border-radius: 10px; padding: 16px; box-shadow: 0 1px 2px rgba(0,0,0,0.03); }}
    .kpi-label {{ font-size: 12px; color: #64748b; text-transform: uppercase; letter-spacing: 0.04em; }}
    .kpi-val {{ font-size: 26px; font-weight: 700; margin-top: 6px; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(340px, 1fr)); gap: 16px; }}
    .bar-row {{ margin: 10px 0; }}
    .bar-head {{ display: flex; justify-content: space-between; font-size: 13px; margin-bottom: 4px; }}
    .track {{ height: 12px; background: #e2e8f0; border-radius: 6px; overflow: hidden; }}
    .fill {{ height: 100%; background: #2563eb; border-radius: 6px; }}
    .fill.warn {{ background: #dc2626; }}
    .note {{ font-size: 12px; color: #64748b; margin-top: 16px; }}
  </style>
</head>
<body>
  <div class="wrap">
    <header>
      <div>
        <h1>Employee Attrition Analysis — Interactive HR Preview</h1>
        <div style="font-size:13px;color:#475569;">Project 10 | Interactive companion preview for Power BI slicers (Department &amp; Gender)</div>
      </div>
      <div class="slicers">
        <label>Department:
          <select id="deptFilter">
            <option value="ALL">All Departments</option>
            {dept_options}
          </select>
        </label>
        <label>Gender:
          <select id="genderFilter">
            <option value="ALL">All Genders</option>
            {gender_options}
          </select>
        </label>
      </div>
    </header>

    <section class="kpis" id="kpiCards"></section>
    <section class="grid">
      <div class="card"><h3>Attrition by Department</h3><div id="chartDept"></div></div>
      <div class="card"><h3>Attrition by Tenure Band</h3><div id="chartTenure"></div></div>
      <div class="card"><h3>Attrition by Salary Band</h3><div id="chartSalary"></div></div>
      <div class="card"><h3>Attrition by OverTime</h3><div id="chartOvertime"></div></div>
    </section>
    <p class="note">Note: Small-sample departments (N &lt; 5) are marked with [Small N] to prevent misleading rate spikes.</p>
  </div>

  <script>
    const DATA = {json.dumps(compact_rows)};
    const TENURE_ORDER = ["0-1 Years", "2-5 Years", "6-10 Years", "10+ Years", "Unknown"];
    const SALARY_ORDER = ["Low (<3000)", "Lower-Mid (3000-5999)", "Upper-Mid (6000-9999)", "High (10000+)"];

    function groupStats(rows, key, order) {{
      const map = new Map();
      rows.forEach(r => {{
        const k = r[key];
        if (!map.has(k)) map.set(k, {{ total: 0, left: 0 }});
        const cur = map.get(k);
        cur.total += 1;
        cur.left += r.a;
      }});
      const keys = order ? order.filter(k => map.has(k)) : Array.from(map.keys()).sort();
      return keys.map(k => {{
        const v = map.get(k);
        return {{ label: k, total: v.total, left: v.left, rate: v.total ? (v.left / v.total) * 100 : 0 }};
      }});
    }}

    function renderBars(elId, stats) {{
      const el = document.getElementById(elId);
      const maxRate = Math.max(10, ...stats.map(s => s.rate));
      el.innerHTML = stats.map(s => {{
        const w = (s.rate / maxRate) * 100;
        const small = s.total < 5 ? ' [Small N]' : '';
        const cls = s.rate >= 25 ? 'fill warn' : 'fill';
        return `<div class="bar-row">
          <div class="bar-head"><span>${{s.label}}${{small}}</span><span><strong>${{s.rate.toFixed(1)}}%</strong> (${{s.left}}/${{s.total}})</span></div>
          <div class="track"><div class="${{cls}}" style="width:${{w.toFixed(1)}}%"></div></div>
        </div>`;
      }}).join('');
    }}

    function update() {{
      const d = document.getElementById('deptFilter').value;
      const g = document.getElementById('genderFilter').value;
      const filtered = DATA.filter(r => (d === 'ALL' || r.d === d) && (g === 'ALL' || r.g === g));
      const total = filtered.length;
      const left = filtered.reduce((acc, r) => acc + r.a, 0);
      const rate = total ? (left / total) * 100 : 0;
      const avgInc = total ? filtered.reduce((acc, r) => acc + r.inc, 0) / total : 0;
      const validTen = filtered.filter(r => r.ten !== '' && r.ten !== null);
      const avgTen = validTen.length ? validTen.reduce((acc, r) => acc + Number(r.ten), 0) / validTen.length : 0;

      document.getElementById('kpiCards').innerHTML = `
        <div class="card"><div class="kpi-label">Total Employees</div><div class="kpi-val">${{total}}</div></div>
        <div class="card"><div class="kpi-label">Attrited Employees</div><div class="kpi-val">${{left}}</div></div>
        <div class="card"><div class="kpi-label">Attrition Rate</div><div class="kpi-val">${{rate.toFixed(2)}}%</div></div>
        <div class="card"><div class="kpi-label">Avg Monthly Income</div><div class="kpi-val">$${{avgInc.toFixed(0)}}</div></div>
        <div class="card"><div class="kpi-label">Avg Tenure (Yrs)</div><div class="kpi-val">${{avgTen.toFixed(1)}}</div></div>
      `;
      renderBars('chartDept', groupStats(filtered, 'd'));
      renderBars('chartTenure', groupStats(filtered, 't', TENURE_ORDER));
      renderBars('chartSalary', groupStats(filtered, 's', SALARY_ORDER));
      renderBars('chartOvertime', groupStats(filtered, 'o', ['Yes', 'No']));
    }}

    document.getElementById('deptFilter').addEventListener('change', update);
    document.getElementById('genderFilter').addEventListener('change', update);
    update();
  </script>
</body>
</html>
"""
    output_html.parent.mkdir(parents=True, exist_ok=True)
    output_html.write_text(page, encoding="utf-8")
