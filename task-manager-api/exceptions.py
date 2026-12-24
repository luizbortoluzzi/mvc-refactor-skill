"""Exceções de domínio. Não conhecem HTTP: o middleware de erros as traduz em status."""


class AppError(Exception):
    def __init__(self, message):
        super().__init__(message)
        self.message = message


class ValidationError(AppError):
    pass


class NotFoundError(AppError):
    pass


class ConflictError(AppError):
    pass


class AuthenticationError(AppError):
    pass


class ForbiddenError(AppError):
    pass


class PersistenceError(AppError):
    """Falha ao gravar no banco; a mensagem é segura para o cliente."""
