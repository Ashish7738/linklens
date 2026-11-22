from flask import Blueprint, current_app, jsonify, redirect, render_template_string, request

from models import Click, Link, db, utcnow
from utils import (
    daily_series,
    get_client_ip,
    lookup_country,
    parse_referrer,
    parse_user_agent,
    short_url,
)

bp = Blueprint("redirect", __name__)

STATS_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Stats for {{ slug }} - LinkLens</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.3/dist/chart.umd.min.js"></script>
</head>
<body class="bg-slate-50 min-h-screen text-slate-800">
  <main class="max-w-3xl mx-auto p-6">
    <p class="text-indigo-600 font-bold text-xl mb-6">&#128269; LinkLens</p>
    <h1 class="text-2xl font-semibold">Public stats</h1>
    <p class="font-mono text-sm text-slate-500 mt-1 break-all">{{ short_url }}</p>
    {% if expired %}
    <p class="inline-block mt-3 text-xs bg-amber-100 text-amber-800 px-2 py-1 rounded">This link has expired</p>
    {% endif %}
    <div class="grid grid-cols-2 gap-4 mt-6">
      <div class="bg-white rounded-xl shadow p-5">
        <p class="text-sm text-slate-500">Total clicks</p>
        <p class="text-3xl font-bold">{{ total }}</p>
      </div>
      <div class="bg-white rounded-xl shadow p-5">
        <p class="text-sm text-slate-500">Last 7 days</p>
        <p class="text-3xl font-bold">{{ week_total }}</p>
      </div>
    </div>
    <div class="bg-white rounded-xl shadow p-5 mt-6">
      <h2 class="font-semibold mb-3">Clicks, last 7 days</h2>
      <canvas id="chart" height="120"></canvas>
    </div>
    <p class="text-xs text-slate-400 mt-6">Powered by LinkLens</p>
  </main>
  <script>
    const series = {{ series|tojson }};
    new Chart(document.getElementById('chart'), {
      type: 'line',
      data: {
        labels: series.labels,
        datasets: [{
          label: 'Clicks',
          data: series.values,
          borderColor: '#4f46e5',
          backgroundColor: 'rgba(79,70,229,0.15)',
          fill: true,
          tension: 0.3
        }]
      },
      options: {
        plugins: { legend: { display: false } },
        scales: { y: { beginAtZero: true, ticks: { precision: 0 } } }
      }
    });
  </script>
</body>
</html>
"""


@bp.route("/r/<string:slug>")
def follow(slug):
    link = Link.query.filter_by(slug=slug).first()
    if link is None:
        return jsonify(error="not_found", message="Short link not found"), 404
    if link.expires_at is not None and link.expires_at < utcnow():
        return jsonify(error="gone", message="This link has expired"), 410

    target = link.original_url
    link_id = link.id
    try:
        agent = parse_user_agent(request.headers.get("User-Agent", ""))
        db.session.add(
            Click(
                link_id=link_id,
                referrer=parse_referrer(request.referrer),
                browser=agent["browser"],
                os=agent["os"],
                device=agent["device"],
                country=lookup_country(get_client_ip()),
            )
        )
        db.session.commit()
    except Exception:
        db.session.rollback()
        current_app.logger.exception("Could not record click for %s", slug)

    return redirect(target, code=302)


@bp.route("/stats/<string:slug>")
def public_stats(slug):
    link = Link.query.filter_by(slug=slug).first()
    if link is None:
        return jsonify(error="not_found", message="Short link not found"), 404

    series = daily_series(link.id, 7)
    total = Click.query.filter_by(link_id=link.id).count()
    expired = link.expires_at is not None and link.expires_at < utcnow()
    return render_template_string(
        STATS_TEMPLATE,
        slug=link.slug,
        short_url=short_url(link.slug),
        total=total,
        week_total=sum(series["values"]),
        series=series,
        expired=expired,
    )
