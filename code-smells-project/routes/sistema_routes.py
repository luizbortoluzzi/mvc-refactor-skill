from flask import Blueprint, current_app, jsonify, request

from controllers import admin_controller, sistema_controller
from database.connection import get_db
from middlewares.admin_auth import requer_admin

bp = Blueprint("sistema", __name__)


@bp.get("/")
def index():
    body, status = sistema_controller.index()
    return jsonify(body), status


@bp.get("/health")
def health_check():
    body, status = sistema_controller.health(
        get_db(), current_app.config["APP_ENV"], current_app.config["DEBUG"]
    )
    return jsonify(body), status


@bp.post("/admin/reset-db")
@requer_admin
def reset_database():
    body, status = admin_controller.resetar_banco(get_db())
    return jsonify(body), status


@bp.post("/admin/query")
@requer_admin
def executar_query():
    body, status = admin_controller.executar_query(get_db(), request.get_json(silent=True))
    return jsonify(body), status
