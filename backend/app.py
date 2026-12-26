"""Flask application entrypoint for the VidyaSetu backend."""

from flask import Flask, jsonify
from flask_cors import CORS
from config import Config
from database import init_db
from routes import ALL_BLUEPRINTS


def create_app(config_class=Config, config_overrides=None):
    """Initialize and configure the VidyaSetu Flask application."""
    application = Flask(__name__)
    application.config.from_object(config_class)
    if config_overrides:
        application.config.update(config_overrides)

    CORS(
        application,
        resources={r"/api/*": {"origins": application.config["CORS_ORIGINS"]}},
    )

    init_db(application.config["DATABASE_PATH"])
    for blueprint in ALL_BLUEPRINTS:
        application.register_blueprint(blueprint)
    register_error_handlers(application)

    return application


def register_error_handlers(application):
    """Register consistent JSON error handlers for common HTTP errors."""

    @application.errorhandler(400)
    def bad_request(error):
        return jsonify({"status": "error", "message": str(error.description)}), 400

    @application.errorhandler(404)
    def not_found(_error):
        return jsonify({"status": "error", "message": "Resource not found"}), 404

    @application.errorhandler(405)
    def method_not_allowed(_error):
        return jsonify({"status": "error", "message": "Method not allowed"}), 405

    @application.errorhandler(500)
    def internal_server_error(_error):
        return jsonify({"status": "error", "message": "Internal server error"}), 500


if __name__ == "__main__":
    app = create_app()
    app.run(
        host=app.config["HOST"],
        port=app.config["PORT"],
        debug=app.config["DEBUG"],
    )
