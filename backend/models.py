from datetime import datetime, timezone

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def utcnow():
    """Naive UTC datetime (all timestamps are stored as UTC)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    links = db.relationship("Link", backref="owner", cascade="all, delete-orphan")


class Link(db.Model):
    __tablename__ = "links"

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(20), unique=True, nullable=False, index=True)
    original_url = db.Column(db.String(2048), nullable=False)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    expires_at = db.Column(db.DateTime, nullable=True)

    clicks = db.relationship(
        "Click", backref="link", cascade="all, delete-orphan", passive_deletes=True
    )


class Click(db.Model):
    __tablename__ = "clicks"

    id = db.Column(db.Integer, primary_key=True)
    link_id = db.Column(
        db.Integer, db.ForeignKey("links.id", ondelete="CASCADE"), nullable=False
    )
    clicked_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    referrer = db.Column(db.String(255), nullable=False, default="Direct")
    browser = db.Column(db.String(80), nullable=False, default="Unknown")
    os = db.Column(db.String(80), nullable=False, default="Unknown")
    device = db.Column(db.String(20), nullable=False, default="Other")
    country = db.Column(db.String(80), nullable=False, default="Unknown")

    __table_args__ = (db.Index("ix_clicks_link_time", "link_id", "clicked_at"),)
