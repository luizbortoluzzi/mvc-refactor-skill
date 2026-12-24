from flask import Blueprint, jsonify

from controllers import relatorio_controller
from database.connection import get_db

bp = Blueprint("relatorios", __name__)


@bp.get("/relatorios/vendas")
def relatorio_vendas():
    body, status = relatorio_controller.vendas(get_db())
    return jsonify(body), status
