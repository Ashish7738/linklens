import os
import re
import secrets
from datetime import timedelta
from functools import wraps
from urllib.parse import urlparse

import geoip2.database
import user_agents
from flask import current_app, request
from flask_jwt_extended import verify_jwt_in_request
from sqlalchemy import func

from models import Click, Link, db, utcnow

SLUG_RE = re.compile(r"^[a-zA-Z0-9_-]{3,20}$")

GEOIP_DB_PATH = os.environ.get("GEOIP_DB_PATH", "/app/geoip/GeoLite2-Country.mmdb")
_geo_reader = None
_geo_checked = False


def error(status, key, message):
    return {"error": key, "message": message}, status


def jwt_required_json(fn):
    """JWT guard that always answers with a clean JSON 401."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            verify_jwt_in_request()
        except Exception:
            return error(401, "unauthorized", "Missing or invalid authentication token")
        return fn(*args, **kwargs)

    return wrapper


def short_url(slug):
    return f"{current_app.config['BASE_URL']}/r/{slug}"


def generate_slug():
    for _ in range(20):
        slug = secrets.token_urlsafe(5)[:7]
        if Link.query.filter_by(slug=slug).first() is None:
            return slug
    raise RuntimeError("Could not generate a unique slug")


def parse_user_agent(ua_string):
    ua = user_agents.parse(ua_string or "")
    if ua.is_bot:
        device = "Other"
    elif ua.is_tablet:
        device = "Tablet"
    elif ua.is_mobile:
        device = "Mobile"
    elif ua.is_pc:
        device = "Desktop"
    else:
        device = "Other"
    return {
        "browser": (ua.browser.family or "Unknown")[:80],
        "os": (ua.os.family or "Unknown")[:80],
        "device": device,
    }


def parse_referrer(referrer):
    if not referrer:
        return "Direct"
    host = urlparse(referrer).netloc
    return (host or "Direct")[:255]


def get_client_ip():
    real_ip = request.headers.get("X-Real-IP")
    if real_ip:
        return real_ip.strip()
    forwarded = request.headers.get("X-Forwarded-For", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.remote_addr or ""


def _get_geo_reader():
    global _geo_reader, _geo_checked
    if not _geo_checked:
        _geo_checked = True
        if os.path.isfile(GEOIP_DB_PATH):
            try:
                _geo_reader = geoip2.database.Reader(GEOIP_DB_PATH)
            except Exception:
                _geo_reader = None
    return _geo_reader


def lookup_country(ip):
    """Return a country name, or 'Unknown' if the GeoLite2 DB is missing/IP not found."""
    reader = _get_geo_reader()
    if reader is None or not ip:
        return "Unknown"
    try:
        return (reader.country(ip).country.name or "Unknown")[:80]
    except Exception:
        return "Unknown"


def daily_series(link_id, days):
    start = utcnow().replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(
        days=days - 1
    )
    rows = (
        db.session.query(func.date(Click.clicked_at), func.count(Click.id))
        .filter(Click.link_id == link_id, Click.clicked_at >= start)
        .group_by(func.date(Click.clicked_at))
        .all()
    )
    counts = {str(day): total for day, total in rows}
    labels, values = [], []
    for i in range(days):
        label = (start + timedelta(days=i)).date().isoformat()
        labels.append(label)
        values.append(counts.get(label, 0))
    return {"labels": labels, "values": values}


def top_n(link_id, column, limit=5):
    rows = (
        db.session.query(column, func.count(Click.id))
        .filter(Click.link_id == link_id)
        .group_by(column)
        .order_by(func.count(Click.id).desc())
        .limit(limit)
        .all()
    )
    return [{"name": name or "Unknown", "count": count} for name, count in rows]


def build_analytics(link):
    return {
        "slug": link.slug,
        "short_url": short_url(link.slug),
        "original_url": link.original_url,
        "total_clicks": Click.query.filter_by(link_id=link.id).count(),
        "clicks_over_time": daily_series(link.id, 30),
        "top_referrers": top_n(link.id, Click.referrer, 5),
        "devices": top_n(link.id, Click.device, 10),
        "top_countries": top_n(link.id, Click.country, 5),
    }
