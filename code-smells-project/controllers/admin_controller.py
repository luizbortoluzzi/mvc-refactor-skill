"""Casos de uso administrativos. A autorização fica no middleware."""
import logging

from database.connection import transacao
from errors import SqlAdminError, ValidationError
from models import admin as admin_model

logger = logging.getLogger(__name__)


def resetar_banco(db):
    with transacao(db):
        admin_model.apagar_tudo(db)
    logger.warning("Banco de dados resetado via /admin/reset-db")
    return {"mensagem": "Banco de dados resetado", "sucesso": True}, 200


def executar_query(db, dados):
    if not isinstance(dados, dict):
        raise ValidationError("Dados inválidos")
    sql = dados.get("sql", "")
    if not sql:
        raise ValidationError("Query não informada")
    if not isinstance(sql, str):
        raise ValidationError("Dados inválidos")
    try:
        with transacao(db):
            linhas = admin_model.executar_sql(db, sql)
    except SqlAdminError as exc:
        return {"erro": exc.message}, 500
    if linhas is not None:
        return {"dados": linhas, "sucesso": True}, 200
    return {"mensagem": "Query executada", "sucesso": True}, 200
