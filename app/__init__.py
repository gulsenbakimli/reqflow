import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def create_app(test_config=None):
    app = Flask(__name__, template_folder="../templates", static_folder="../static")

    # Config & secrets come strictly from environment variables
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-change-me")
    db_url = os.environ.get("DATABASE_URL", "sqlite:///reqflow.db")
    if db_url.startswith("postgres://"):
        db_url = db_url.replace("postgres://", "postgresql://", 1)
    app.config["SQLALCHEMY_DATABASE_URI"] = db_url
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    max_mb = int(os.environ.get("MAX_UPLOAD_MB", "5"))
    app.config["MAX_CONTENT_LENGTH"] = max_mb * 1024 * 1024
    app.config["MAX_UPLOAD_MB"] = max_mb
    app.config["ALLOWED_EXTENSIONS"] = {"png", "jpg", "jpeg", "pdf"}
    app.config["AI_ENABLED"] = os.environ.get("AI_ENABLED", "false").lower() == "true"

    if test_config:
        app.config.update(test_config)

    db.init_app(app)

    from app.health import health_bp
    from app.routes import api_bp

    app.register_blueprint(health_bp)
    app.register_blueprint(api_bp)

    with app.app_context():
        db_url = os.environ.get("DATABASE_URL", "sqlite:///reqflow.db")
    if db_url.startswith("postgres://"):
        db_url = db_url.replace("postgres://", "postgresql://", 1)
    app.config["SQLALCHEMY_DATABASE_URI"] = db_url
    db.create_all()

    return app