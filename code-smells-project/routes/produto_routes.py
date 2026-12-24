from flask import Blueprint, jsonify, request

from controllers import produto_controller
from database.connection import get_db

bp = Blueprint("produtos", __name__)


@bp.get("/produtos")
def listar_produtos():
    body, status = produto_controller.listar(get_db())
    return jsonify(body), status


@bp.get("/produtos/busca")
def buscar_produtos():
    body, status = produto_controller.buscar(get_db(), request.args)
    return jsonify(body), status


@bp.get("/produtos/<int:produto_id>")
def buscar_produto(produto_id):
    body, status = produto_controller.detalhar(get_db(), produto_id)
    return jsonify(body), status


@bp.post("/produtos")
def criar_produto():
    body, status = produto_controller.criar(get_db(), request.get_json(silent=True))
    return jsonify(body), status


@bp.put("/produtos/<int:produto_id>")
def atualizar_produto(produto_id):
    body, status = produto_controller.atualizar(get_db(), produto_id, request.get_json(silent=True))
    return jsonify(body), status


@bp.delete("/produtos/<int:produto_id>")
def deletar_produto(produto_id):
    body, status = produto_controller.deletar(get_db(), produto_id)
    return jsonify(body), status
