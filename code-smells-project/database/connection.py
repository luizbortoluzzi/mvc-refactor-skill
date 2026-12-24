"""Conexão SQLite: uma por request (flask.g), fechada no teardown."""
import sqlite3
from contextlib import contextmanager

from flask import current_app, g


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def get_db():
    if "db" not in g:
        g.db = connect(current_app.config["DATABASE_PATH"])
    return g.db


def close_db(_exc=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()  # transação não confirmada é descartada


@contextmanager
def transacao(conn):
    """Commit no sucesso, rollback em qualquer exceção."""
    with conn:
        yield conn


def init_app(app):
    app.teardown_appcontext(close_db)
