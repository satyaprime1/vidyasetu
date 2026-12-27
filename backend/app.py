"""Flask application entrypoint for the VidyaSetu backend."""

from pathlib import Path
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from flask import Flask
from werkzeug.exceptions import HTTPException
from flask_cors import CORS
from cli import (
    register_auth_commands,
    register_backup_commands,
    register_contract_commands,
    register_disaster_recovery_commands,
    register_integrity_commands,
    register_student_portability_commands,
)
from config import Config
from database import init_db
from routes import ALL_BLUEPRINTS
from services.ai_provider import (
    create_default_assistant_provider,
    get_assistant_provider,
    register_assistant_provider,
)
from services.observability import init_observability
from services.validation import error_response


def create_app(config_class=Config, config_overrides=None):
    """Initialize and configure the VidyaSetu Flask application."""
    application = Flask(__name__)
    application.config.from_object(config_class)
    if config_overrides:
        application.config.update(config_overrides)

    if (
        str(application.config.get("APP_ENV", "development")).lower() == "production"
        and application.config.get("AUTH_ALLOW_LEGACY_DEV_MODE", False)
    ):
        raise RuntimeError(
            "AUTH_ALLOW_LEGACY_DEV_MODE cannot be enabled in production"
        )

    CORS(
        application,
        resources={r"/api/*": {"origins": application.config["CORS_ORIGINS"]}},
    )

    init_observability(application)
    init_db(application.config["DATABASE_PATH"])
    if (
        not application.config.get("TESTING", False)
        and get_assistant_provider() is None
    ):
        provider = create_default_assistant_provider()
        if provider is not None:
            register_assistant_provider(provider)
        else:
            application.logger.warning(
                "VidyaSetu AI provider could not be initialized; /api/assistant will return 503"
            )
    for blueprint in ALL_BLUEPRINTS:
        application.register_blueprint(blueprint)
    register_auth_commands(application)
    register_backup_commands(application)
    register_contract_commands(application)
    register_disaster_recovery_commands(application)
    register_integrity_commands(application)
    register_student_portability_commands(application)
    register_error_handlers(application)

    return application


def register_error_handlers(application):
    """Register consistent JSON error handlers for common HTTP errors."""

    @application.errorhandler(400)
    def bad_request(error):
        return error_response(str(error.description), 400)

    @application.errorhandler(404)
    def not_found(_error):
        return error_response("Resource not found", 404)

    @application.errorhandler(405)
    def method_not_allowed(_error):
        return error_response("Method not allowed", 405)

    @application.errorhandler(413)
    def payload_too_large(_error):
        return error_response("Request payload too large", 413)

    @application.errorhandler(429)
    def too_many_requests(_error):
        return error_response("Rate limit exceeded", 429)

    @application.errorhandler(500)
    def internal_server_error(_error):
        return error_response("Internal server error", 500)

    @application.errorhandler(Exception)
    def unhandled_exception(error):
        if isinstance(error, HTTPException):
            return error_response(str(error.description), error.code or 500)
        application.logger.exception("Unhandled backend exception")
        return error_response("Internal server error", 500)


if __name__ == "__main__":
    app = create_app()
    app.run(
        host=app.config["HOST"],
        port=app.config["PORT"],
        debug=app.config["DEBUG"],
    )
