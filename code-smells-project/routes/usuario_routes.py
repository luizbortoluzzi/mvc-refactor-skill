from flask import Blueprint, jsonify, request

from controllers import usuario_controller
from database.connection import get_db

bp = Blueprint("usuarios", __name__)


@bp.get("/usuarios")
def listar_usuarios():
    body, status = usuario_controller.listar(get_db())
    return jsonify(body), status


@bp.get("/usuarios/<int:usuario_id>")
def buscar_usuario(usuario_id):
    body, status = usuario_controller.detalhar(get_db(), usuario_id)
    return jsonify(body), status


@bp.post("/usuarios")
def criar_usuario():
    body, status = usuario_controller.criar(get_db(), request.get_json(silent=True))
    return jsonify(body), status


@bp.post("/login")
def login():
    body, status = usuario_controller.login(get_db(), request.get_json(silent=True))
    return jsonify(body), status
