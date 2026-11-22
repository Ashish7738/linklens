import re

from flask import request
from flask_jwt_extended import create_access_token
from flask_restx import Namespace, Resource, fields
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from models import User, db
from utils import error

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

ns = Namespace("auth", description="Registration and login", path="/auth")

credentials = ns.model(
    "Credentials",
    {
        "email": fields.String(required=True, example="you@example.com"),
        "password": fields.String(required=True, example="min-8-characters"),
    },
)


def _read_credentials():
    data = request.get_json(silent=True) or {}
    email = data.get("email")
    password = data.get("password")
    if not isinstance(email, str) or not isinstance(password, str):
        return None, None
    return email.strip().lower(), password


@ns.route("/register")
class Register(Resource):
    @ns.expect(credentials)
    @ns.doc(description="Create a new user account")
    def post(self):
        email, password = _read_credentials()
        if not email or not EMAIL_RE.match(email) or len(email) > 255:
            return error(400, "bad_request", "A valid email is required")
        if not password or len(password) < 8 or len(password) > 128:
            return error(400, "bad_request", "Password must be 8-128 characters")
        if User.query.filter_by(email=email).first():
            return error(409, "conflict", "Email is already registered")

        user = User(email=email, password_hash=generate_password_hash(password))
        db.session.add(user)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return error(409, "conflict", "Email is already registered")
        return {"message": "User created"}, 201


@ns.route("/login")
class Login(Resource):
    @ns.expect(credentials)
    @ns.doc(description="Exchange credentials for a JWT access token")
    def post(self):
        email, password = _read_credentials()
        if not email or not password:
            return error(400, "bad_request", "Email and password are required")
        user = User.query.filter_by(email=email).first()
        if user is None or not check_password_hash(user.password_hash, password):
            return error(401, "unauthorized", "Invalid email or password")
        token = create_access_token(identity=str(user.id))
        return {"access_token": token, "token_type": "Bearer"}, 200
