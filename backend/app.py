from flask import Blueprint, Flask, jsonify
from flask_jwt_extended import JWTManager
from flask_restx import Api, Namespace, Resource

from config import load_config
from models import db
from routes.auth import ns as auth_ns
from routes.links import ns as links_ns
from routes.redirect import bp as redirect_bp


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(load_config() if test_config is None else test_config)

    db.init_app(app)
    JWTManager(app)

    api_bp = Blueprint("api", __name__, url_prefix="/api")
    api = Api(
        api_bp,
        doc="/docs",
        title="LinkLens API",
        version="1.0",
        description="URL shortener with click analytics",
        authorizations={
            "Bearer": {
                "type": "apiKey",
                "in": "header",
                "name": "Authorization",
                "description": "Format: Bearer <access_token>",
            }
        },
    )

    health_ns = Namespace("health", description="Health check", path="/health")

    @health_ns.route("")
    class Health(Resource):
        def get(self):
            return {"status": "ok"}, 200

    api.add_namespace(health_ns)
    api.add_namespace(auth_ns)
    api.add_namespace(links_ns)

    app.register_blueprint(api_bp)
    app.register_blueprint(redirect_bp)

    @app.errorhandler(400)
    def bad_request(_):
        return jsonify(error="bad_request", message="Bad request"), 400

    @app.errorhandler(404)
    def not_found(_):
        return jsonify(error="not_found", message="Resource not found"), 404

    @app.errorhandler(405)
    def method_not_allowed(_):
        return jsonify(error="method_not_allowed", message="Method not allowed"), 405

    @app.errorhandler(500)
    def server_error(_):
        return jsonify(error="server_error", message="Internal server error"), 500

    with app.app_context():
        db.create_all()
        # Gunicorn runs with --preload: drop pooled connections before forking workers.
        db.engine.dispose()

    return app
