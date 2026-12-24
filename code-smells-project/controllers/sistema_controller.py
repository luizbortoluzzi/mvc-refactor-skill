"""Índice da API e health check."""
import logging

from config.settings import API_VERSION
from models import pedido as pedido_model
from models import produto as produto_model
from models import usuario as usuario_model

logger = logging.getLogger(__name__)

ERRO_INTERNO = "Erro interno do servidor"


def index():
    return {
        "mensagem": "Bem-vindo à API da Loja",
        "versao": API_VERSION,
        "endpoints": {
            "produtos": "/produtos",
            "usuarios": "/usuarios",
            "pedidos": "/pedidos",
            "login": "/login",
            "relatorios": "/relatorios/vendas",
            "health": "/health",
        },
    }, 200


def health(db, ambiente, debug):
    try:
        counts = {
            "produtos": produto_model.contar(db),
            "usuarios": usuario_model.contar(db),
            "pedidos": pedido_model.contar(db),
        }
    except Exception:  # health reporta a falha no próprio envelope
        logger.exception("Health check falhou")
        return {"status": "erro", "detalhes": ERRO_INTERNO}, 500
    return {
        "status": "ok",
        "database": "connected",
        "counts": counts,
        "versao": API_VERSION,
        "ambiente": ambiente,
        "debug": debug,
    }, 200
