from flask import Blueprint, jsonify
from sqlalchemy import text
from app import db

health_bp = Blueprint("health", __name__)


@health_bp.route("/health/live", methods=["GET"])
@health_bp.route("/health/live", methods=["GET"])
def live():
    return jsonify({"status": "alive"}), 200


@health_bp.route("/health/ready", methods=["GET"])
def ready():
    try:
        db.session.execute(text("SELECT 1"))
        return jsonify({"status": "ready"}), 200
    except Exception:
        return jsonify({"status": "not_ready"}), 503