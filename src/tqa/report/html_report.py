"""tqa.report.html_report — Self-contained HTML report for QA findings.

The output file is fully self-contained:
  - Inline ``<style>`` block only — no external CSS/JS/CDN links.
  - All user-supplied text is Jinja2-autoescaped.
  - Written as UTF-8 with an explicit ``charset`` meta tag.
"""
from __future__ import annotations

from jinja2 import Environment, BaseLoader

from tqa.config import Config
from tqa.engine import QaResult
from tqa.report.legend import legend_rows

# ---------------------------------------------------------------------------
# Jinja2 template — kept inline so the module is self-contained.
# autoescape=True ensures all {{ variables }} are HTML-escaped.
# ---------------------------------------------------------------------------
_TEMPLATE_SRC = """\
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Translation QA Report</title>
  <style>
    body { font-family: Arial, sans-serif; margin: 2em; color: #222; }
    h1 { color: #1a3a5c; }
    h2 { color: #2c5f8a; border-bottom: 1px solid #ccc; padding-bottom: 4px; }
    table { border-collapse: collapse; width: 100%; margin-bottom: 2em; }
    th { background: #1a3a5c; color: #fff; padding: 6px 10px; text-align: left; }
    td { border: 1px solid #ccc; padding: 6px 10px; vertical-align: top; }
    tr:nth-child(even) { background: #f5f8fb; }
    .sev-high { color: #c0392b; font-weight: bold; }
    .sev-medium { color: #d35400; }
    .sev-low { color: #7f8c8d; }
    .legend-swatch { display: inline-block; width: 16px; height: 16px;
                     border: 1px solid #999; margin-right: 6px; vertical-align: middle; }
    .summary-table td:first-child { font-weight: bold; }
  </style>
</head>
<body>
  <h1>Translation QA Report</h1>

  <h2>Summary</h2>
  <table class="summary-table">
    <tr><th>Metric</th><th>Count</th></tr>
    {% for key, val in summary.items() %}
    <tr><td>{{ key }}</td><td>{{ val }}</td></tr>
    {% endfor %}
  </table>

  <h2>Legend</h2>
  <table>
    <tr><th>Category</th><th>Highlight color</th><th>Label</th></tr>
    {% for cat_val, color_name, label in legend %}
    <tr>
      <td>{{ cat_val }}</td>
      <td>{{ color_name }}</td>
      <td>{{ label }}</td>
    </tr>
    {% endfor %}
  </table>

  <h2>Findings</h2>
  {% if findings %}
  <table>
    <tr>
      <th>ID</th>
      <th>Category</th>
      <th>Severity</th>
      <th>Segment</th>
      <th>Source text</th>
      <th>Target text</th>
      <th>Message</th>
      <th>Confidence</th>
    </tr>
    {% for f in findings %}
    <tr>
      <td>{{ f.id }}</td>
      <td>{{ f.category.value }}</td>
      <td class="sev-{{ f.severity.value }}">{{ f.severity.value }}</td>
      <td>{{ f.segment_index }}</td>
      <td>{{ f.source_text }}</td>
      <td>{{ f.target_text }}</td>
      <td>{{ f.message }}</td>
      <td>{{ "%.2f"|format(f.confidence) }}</td>
    </tr>
    {% endfor %}
  </table>
  {% else %}
  <p>No findings — translation looks good!</p>
  {% endif %}
</body>
</html>
"""


def write_html(result: QaResult, out_path: str, cfg: Config) -> None:
    """Render a self-contained HTML report and write it to *out_path*.

    Uses Jinja2 with ``autoescape=True`` so all user-supplied strings are
    HTML-escaped.  The output contains no external asset references.
    """
    env = Environment(
        loader=BaseLoader(),
        autoescape=True,
    )
    template = env.from_string(_TEMPLATE_SRC)
    html = template.render(
        summary=result.summary,
        legend=legend_rows(cfg),
        findings=result.findings,
    )
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(html)
