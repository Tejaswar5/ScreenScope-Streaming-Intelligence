"""Application entry point for Netflix Content Intelligence."""
from __future__ import annotations

import logging
import os

from flask import Flask, render_template, session, request, jsonify
from pathlib import Path
import secrets

from config import Config
from routes.api_routes import api_bp
from routes.web_routes import web_bp
from services.analytics_service import AnalyticsService
from services.ai_service import ChatService
from services.data_service import DatasetService
from services.recommendation_service import RecommendationService
from services.persistence import Persistence


def create_app(config_object: type[Config] = Config) -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.config.from_object(config_object)
    app.config.setdefault("DATABASE_PATH", str(Path(app.instance_path) / "nci.sqlite3"))
    app.config.setdefault("UPLOAD_FOLDER", str(Path(app.instance_path) / "imports"))
    app.config.setdefault("MAX_CONTENT_LENGTH", 20 * 1024 * 1024)
    app.extensions["persistence"] = Persistence(app.config["DATABASE_PATH"])

    @app.before_request
    def ensure_browser_session():
        if "browser_id" not in session:
            session["browser_id"] = secrets.token_urlsafe(32)

    @app.before_request
    def protect_state_changing_api_requests():
        protected = request.path.startswith("/api/conversations") or request.path in {"/api/chat", "/api/chat/stream", "/api/data/import"}
        if request.method in {"POST", "PUT", "PATCH", "DELETE"} and protected:
            expected = session.get("csrf_token")
            supplied = request.headers.get("X-CSRF-Token", "")
            import hmac
            if not expected or not hmac.compare_digest(expected, supplied):
                return jsonify({"success": False, "message": "CSRF validation failed. Refresh the page and try again.", "data": None}), 403

    @app.after_request
    def security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        if app.config.get("ENVIRONMENT") == "production":
            response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
        return response
    if hasattr(config_object, "validate"):
        config_object.validate()

    logging.basicConfig(
        level=getattr(logging, app.config.get("LOG_LEVEL", "INFO").upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    logger = logging.getLogger(__name__)

    try:
        active_dataset = app.extensions["persistence"].get_meta("active_dataset_path")
        selected_dataset = active_dataset if active_dataset and Path(active_dataset).exists() else app.config["DATASET_PATH"]
        dataset_service = DatasetService.from_csv(selected_dataset)
        recommendation_service = RecommendationService(dataset_service)
        analytics_service = AnalyticsService(dataset_service)
        app.extensions["dataset_service"] = dataset_service
        app.extensions["recommendation_service"] = recommendation_service
        app.extensions["analytics_service"] = analytics_service
        app.extensions["chat_service"] = ChatService(
            dataset_service, recommendation_service, analytics_service,
            provider=app.config.get("AI_PROVIDER", "openai"),
            api_key=app.config.get("AI_API_KEY", ""),
            model=app.config.get("AI_MODEL", "gpt-4o-mini"),
            base_url=app.config.get("AI_BASE_URL", "https://api.openai.com/v1"),
            timeout=app.config.get("AI_TIMEOUT_SECONDS", 25),
        )
        app.extensions["dataset_error"] = None
        logger.info("Loaded %s content records from %s", len(dataset_service.frame), app.config["DATASET_PATH"])
    except Exception as exc:  # Keep the UI available so a missing CSV has a useful message.
        logger.exception("Dataset initialization failed")
        app.extensions["dataset_service"] = None
        app.extensions["recommendation_service"] = None
        app.extensions["analytics_service"] = None
        app.extensions["chat_service"] = None
        app.extensions["dataset_error"] = (
            "The catalog could not be loaded. Check that 'Netflix dataset.csv' exists in the project's data folder."
        )

    app.register_blueprint(web_bp)
    app.register_blueprint(api_bp)

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("404.html"), 404

    @app.errorhandler(500)
    def internal_error(_error):
        logger.exception("Unhandled application error")
        return render_template("500.html"), 500

    return app


app = create_app()

if __name__ == "__main__":
    # Debug is deliberately opt-in and disabled by default.
    app.run(
        host=os.getenv("HOST", "127.0.0.1"),
        port=int(os.getenv("PORT", "5000")),
        debug=app.config.get("DEBUG", False),
    )
