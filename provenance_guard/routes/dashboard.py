from html import escape

from flask import Blueprint

from provenance_guard.analytics import get_dashboard_metrics

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.get("/dashboard")
def dashboard():
    metrics = get_dashboard_metrics()
    return _render_dashboard(metrics)


def _render_dashboard(metrics):
    result_items = "".join(
        f"<li><strong>{escape(result)}</strong>: {count}</li>"
        for result, count in metrics["result_counts"].items()
    )
    if not result_items:
        result_items = "<li>No submissions yet.</li>"

    content_type_items = "".join(
        f"<li><strong>{escape(content_type)}</strong>: {count}</li>"
        for content_type, count in metrics["content_type_counts"].items()
    )
    if not content_type_items:
        content_type_items = "<li>No submissions yet.</li>"

    submission_rows = "".join(
        _render_submission_row(submission)
        for submission in metrics["recent_submissions"]
    )
    if not submission_rows:
        submission_rows = (
            "<tr><td colspan='8'>No submissions have been classified yet.</td></tr>"
        )

    appeal_rows = "".join(
        _render_appeal_row(appeal)
        for appeal in metrics["recent_appeals"]
    )
    if not appeal_rows:
        appeal_rows = "<tr><td colspan='5'>No appeals have been filed yet.</td></tr>"

    appeal_rate_percent = round(metrics["appeal_rate"] * 100, 1)
    average_confidence_percent = round(metrics["average_confidence"] * 100, 1)

    return f"""
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Provenance Guard Dashboard</title>
  <style>
    body {{
      color: #1f2937;
      font-family: Arial, sans-serif;
      margin: 32px;
    }}
    h1, h2 {{
      margin-bottom: 8px;
    }}
    .metrics {{
      display: grid;
      gap: 12px;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      margin: 20px 0;
    }}
    .metric {{
      border: 1px solid #d1d5db;
      border-radius: 8px;
      padding: 14px;
    }}
    .metric span {{
      color: #4b5563;
      display: block;
      font-size: 13px;
    }}
    .metric strong {{
      display: block;
      font-size: 28px;
      margin-top: 6px;
    }}
    table {{
      border-collapse: collapse;
      margin: 12px 0 28px;
      width: 100%;
    }}
    th, td {{
      border: 1px solid #d1d5db;
      padding: 8px;
      text-align: left;
      vertical-align: top;
    }}
    th {{
      background: #f3f4f6;
    }}
    .badge {{
      color: #065f46;
      font-weight: 700;
    }}
  </style>
</head>
<body>
  <h1>Provenance Guard Dashboard</h1>
  <section class="metrics" aria-label="Analytics metrics">
    <div class="metric"><span>Total submissions</span><strong>{metrics["total_submissions"]}</strong></div>
    <div class="metric"><span>Appeal rate</span><strong>{appeal_rate_percent}%</strong></div>
    <div class="metric"><span>Average confidence</span><strong>{average_confidence_percent}%</strong></div>
    <div class="metric"><span>Total appeals</span><strong>{metrics["total_appeals"]}</strong></div>
  </section>

  <h2>Detection Pattern</h2>
  <ul>{result_items}</ul>

  <h2>Content Types</h2>
  <ul>{content_type_items}</ul>

  <h2>Recent Submissions</h2>
  <table>
    <thead>
      <tr>
        <th>Content ID</th>
        <th>Creator</th>
        <th>Title</th>
        <th>Type</th>
        <th>Result</th>
        <th>Confidence</th>
        <th>Status</th>
        <th>Certificate</th>
      </tr>
    </thead>
    <tbody>{submission_rows}</tbody>
  </table>

  <h2>Recent Appeals</h2>
  <table>
    <thead>
      <tr>
        <th>Appeal ID</th>
        <th>Content ID</th>
        <th>Status</th>
        <th>Reasoning</th>
        <th>Created</th>
      </tr>
    </thead>
    <tbody>{appeal_rows}</tbody>
  </table>
</body>
</html>
"""


def _render_submission_row(submission):
    badge = submission.get("verified_human_badge") or ""
    if badge:
        badge = f"<span class='badge'>{escape(badge)}</span>"
    return (
        "<tr>"
        f"<td>{escape(submission['content_id'])}</td>"
        f"<td>{escape(submission['creator_id'])}</td>"
        f"<td>{escape(submission['title'])}</td>"
        f"<td>{escape(submission['content_type'])}</td>"
        f"<td>{escape(submission['attribution'])}</td>"
        f"<td>{round(submission['confidence'] * 100, 1)}%</td>"
        f"<td>{escape(submission['status'])}</td>"
        f"<td>{badge}</td>"
        "</tr>"
    )


def _render_appeal_row(appeal):
    return (
        "<tr>"
        f"<td>{escape(appeal['appeal_id'])}</td>"
        f"<td>{escape(appeal['content_id'])}</td>"
        f"<td>{escape(appeal['status'])}</td>"
        f"<td>{escape(appeal['creator_reasoning'])}</td>"
        f"<td>{escape(appeal['created_at'])}</td>"
        "</tr>"
    )
