"""Autorização das rotas administrativas por token vindo do ambiente."""
import hmac
from functools import wraps

from flask import current_app, request

from errors import ForbiddenError

HEADER = "X-Admin-Token"


def requer_admin(handler):
    @wraps(handler)
    def wrapper(*args, **kwargs):
        esperado = current_app.config.get("ADMIN_TOKEN") or ""
        recebido = request.headers.get(HEADER, "")
        # sem ADMIN_TOKEN configurado, ninguém entra
        if not esperado or not hmac.compare_digest(recebido.encode(), esperado.encode()):
            raise ForbiddenError("Acesso negado")
        return handler(*args, **kwargs)
    return wrapper
