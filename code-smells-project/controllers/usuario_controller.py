"""Casos de uso de usuários e login."""
import logging

from database.connection import transacao
from errors import NotFoundError, ValidationError
from models import usuario as usuario_model

logger = logging.getLogger(__name__)


def listar(db):
    return {"dados": usuario_model.listar(db), "sucesso": True}, 200


def detalhar(db, usuario_id):
    usuario = usuario_model.buscar_por_id(db, usuario_id)
    if not usuario:
        raise NotFoundError("Usuário não encontrado")
    return {"dados": usuario, "sucesso": True}, 200


def criar(db, dados):
    if not dados or not isinstance(dados, dict):
        raise ValidationError("Dados inválidos")
    nome = dados.get("nome", "")
    email = dados.get("email", "")
    senha = dados.get("senha", "")
    if not nome or not email or not senha:
        raise ValidationError("Nome, email e senha são obrigatórios")
    if not all(isinstance(valor, str) for valor in (nome, email, senha)):
        raise ValidationError("Nome, email e senha devem ser texto")
    # o tipo nunca vem do cliente: todo cadastro é "cliente"
    with transacao(db):
        usuario_id = usuario_model.criar(db, nome, email, senha)
    logger.info("Usuário criado: id=%s", usuario_id)
    return {"dados": {"id": usuario_id}, "sucesso": True}, 201


def login(db, dados):
    if not isinstance(dados, dict):
        raise ValidationError("Dados inválidos")
    email = dados.get("email", "")
    senha = dados.get("senha", "")
    if not email or not senha:
        raise ValidationError("Email e senha são obrigatórios")
    if not isinstance(email, str) or not isinstance(senha, str):
        raise ValidationError("Email e senha devem ser texto")
    usuario = usuario_model.autenticar(db, email, senha)
    if not usuario:
        logger.info("Login falhou")
        return {"erro": "Email ou senha inválidos", "sucesso": False}, 401
    logger.info("Login bem-sucedido: id=%s", usuario["id"])
    return {"dados": usuario, "sucesso": True, "mensagem": "Login OK"}, 200
