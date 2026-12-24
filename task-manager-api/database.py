import logging

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.exc import SQLAlchemyError

from exceptions import PersistenceError

logger = logging.getLogger(__name__)

db = SQLAlchemy()


def commit(error_message):
    """Confirma a transação da sessão; em falha, desfaz tudo e levanta PersistenceError."""
    try:
        db.session.commit()
    except SQLAlchemyError as exc:
        db.session.rollback()
        logger.exception('Falha ao gravar no banco')
        raise PersistenceError(error_message) from exc
