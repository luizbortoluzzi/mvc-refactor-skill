"""Exceções de domínio, sem conhecimento de HTTP. O middleware as traduz em status."""


class AppError(Exception):
    def __init__(self, message, **extra):
        super().__init__(message)
        self.message = message
        self.extra = extra


class ValidationError(AppError):
    pass


class NotFoundError(AppError):
    pass


class ForbiddenError(AppError):
    pass


class RegraNegocioError(AppError):
    """Violação de regra de negócio (produto inexistente no pedido, estoque insuficiente)."""


class SqlAdminError(AppError):
    """Erro do banco ao executar SQL administrativo; a mensagem é devolvida ao admin."""
