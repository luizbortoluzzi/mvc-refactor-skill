"""Tradução central de exceções em respostas JSON no envelope {"erro": ...}."""
import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from errors import AppError, ForbiddenError, NotFoundError, ValidationError

logger = logging.getLogger(__name__)

STATUS_POR_ERRO = {
    ValidationError: 400,
    ForbiddenError: 403,
    NotFoundError: 404,
}


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(exc):
        body = {"erro": exc.message, **exc.extra}
        return jsonify(body), STATUS_POR_ERRO.get(type(exc), 400)

    @app.errorhandler(Exception)
    def handle_unexpected(exc):
        if isinstance(exc, HTTPException):
            return exc  # preserva 404/405/415 do framework
        logger.exception("Erro não tratado")
        return jsonify({"erro": "Erro interno do servidor"}), 500
