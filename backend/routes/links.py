import io
from datetime import datetime, timezone
from urllib.parse import urlparse

import qrcode
from flask import request, send_file
from flask_jwt_extended import get_jwt_identity
from flask_restx import Namespace, Resource, fields
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from models import Click, Link, db, utcnow
from utils import (
    SLUG_RE,
    build_analytics,
    error,
    generate_slug,
    jwt_required_json,
    short_url,
)

ns = Namespace("links", description="Short link management", path="/links")

create_model = ns.model(
    "CreateLink",
    {
        "url": fields.String(required=True, example="https://example.com/some/long/path"),
        "custom_slug": fields.String(example="my-link"),
        "expires_at": fields.String(example="2030-01-01T00:00:00Z"),
    },
)


def valid_url(value):
    if not isinstance(value, str) or len(value) > 2048:
        return False
    if not value.lower().startswith(("http://", "https://")):
        return False
    return bool(urlparse(value).netloc)


def parse_expiry(value):
    if value in (None, ""):
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        raise ValueError("expires_at must be an ISO 8601 date/time")
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(timezone.utc).replace(tzinfo=None)
    return parsed


def link_dict(link, total_clicks):
    expired = link.expires_at is not None and link.expires_at < utcnow()
    return {
        "slug": link.slug,
        "short_url": short_url(link.slug),
        "stats_url": short_url(link.slug).replace("/r/", "/stats/"),
        "original_url": link.original_url,
        "total_clicks": total_clicks,
        "created_at": link.created_at.isoformat() + "Z",
        "expires_at": link.expires_at.isoformat() + "Z" if link.expires_at else None,
        "expired": expired,
    }


def owned_link(slug):
    user_id = int(get_jwt_identity())
    return Link.query.filter_by(slug=slug, user_id=user_id).first()


@ns.route("")
@ns.doc(security="Bearer")
class LinkList(Resource):
    method_decorators = [jwt_required_json]

    @ns.doc(description="List my links with click counts")
    def get(self):
        user_id = int(get_jwt_identity())
        rows = (
            db.session.query(Link, func.count(Click.id))
            .outerjoin(Click, Click.link_id == Link.id)
            .filter(Link.user_id == user_id)
            .group_by(Link.id)
            .order_by(Link.created_at.desc())
            .all()
        )
        return [link_dict(link, total) for link, total in rows], 200

    @ns.expect(create_model)
    @ns.doc(description="Create a short link")
    def post(self):
        user_id = int(get_jwt_identity())
        data = request.get_json(silent=True) or {}

        url = data.get("url")
        url = url.strip() if isinstance(url, str) else url
        if not valid_url(url):
            return error(400, "bad_request", "url must be a valid http:// or https:// URL")

        try:
            expires_at = parse_expiry(data.get("expires_at"))
        except ValueError as exc:
            return error(400, "bad_request", str(exc))
        if expires_at is not None and expires_at <= utcnow():
            return error(400, "bad_request", "expires_at must be in the future")

        custom = data.get("custom_slug")
        if custom not in (None, ""):
            if not isinstance(custom, str) or not SLUG_RE.match(custom.strip()):
                return error(
                    400,
                    "bad_request",
                    "custom_slug must be 3-20 characters: letters, digits, - or _",
                )
            slug = custom.strip()
            if Link.query.filter_by(slug=slug).first():
                return error(409, "conflict", "That custom slug is already taken")
        else:
            slug = generate_slug()

        link = Link(slug=slug, original_url=url, user_id=user_id, expires_at=expires_at)
        db.session.add(link)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return error(409, "conflict", "That slug is already taken")
        return link_dict(link, 0), 201


@ns.route("/<string:slug>/analytics")
@ns.doc(security="Bearer")
class LinkAnalytics(Resource):
    method_decorators = [jwt_required_json]

    @ns.doc(description="Aggregated analytics for one link")
    def get(self, slug):
        link = owned_link(slug)
        if link is None:
            return error(404, "not_found", "Link not found")
        return build_analytics(link), 200


@ns.route("/<string:slug>")
@ns.doc(security="Bearer")
class LinkItem(Resource):
    method_decorators = [jwt_required_json]

    @ns.doc(description="Delete a link and its click history")
    def delete(self, slug):
        link = owned_link(slug)
        if link is None:
            return error(404, "not_found", "Link not found")
        db.session.delete(link)
        db.session.commit()
        return {"message": "Link deleted"}, 200


@ns.route("/<string:slug>/qrcode")
@ns.doc(security="Bearer")
class LinkQr(Resource):
    method_decorators = [jwt_required_json]

    @ns.doc(description="PNG QR code for the short URL")
    @ns.produces(["image/png"])
    def get(self, slug):
        link = owned_link(slug)
        if link is None:
            return error(404, "not_found", "Link not found")
        image = qrcode.make(short_url(link.slug), box_size=10, border=2)
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        buffer.seek(0)
        return send_file(
            buffer,
            mimetype="image/png",
            as_attachment=False,
            download_name=f"{link.slug}.png",
        )
