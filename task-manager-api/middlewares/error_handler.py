import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from exceptions import (AppError, AuthenticationError, ConflictError, ForbiddenError,
                        NotFoundError, PersistenceError, ValidationError)

logger = logging.getLogger(__name__)

STATUS_BY_ERROR = {
    ValidationError: 400,
    AuthenticationError: 401,
    ForbiddenError: 403,
    NotFoundError: 404,
    ConflictError: 409,
    PersistenceError: 500,
}


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(exc):
        status = STATUS_BY_ERROR.get(type(exc), 500)
        return jsonify({'error': exc.message}), status

    @app.errorhandler(Exception)
    def handle_unexpected(exc):
        if isinstance(exc, HTTPException):
            return exc  # preserva 404/405/415 do framework
        logger.exception('Erro não tratado')
        return jsonify({'error': 'Erro interno'}), 500
