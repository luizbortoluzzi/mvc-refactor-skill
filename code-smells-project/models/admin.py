"""Operações administrativas sobre o banco inteiro."""
import sqlite3

from errors import SqlAdminError

TABELAS_RESET = ("itens_pedido", "pedidos", "produtos", "usuarios")


def apagar_tudo(db):
    for tabela in TABELAS_RESET:  # nomes constantes, nunca vindos do cliente
        db.execute("DELETE FROM " + tabela)


def executar_sql(db, sql):
    """Executa SQL administrativo. Devolve as linhas se for SELECT, senão None."""
    try:
        cur = db.execute(sql)
    except sqlite3.Error as exc:
        raise SqlAdminError(str(exc)) from exc
    if sql.strip().upper().startswith("SELECT"):
        return [dict(row) for row in cur.fetchall()]
    return None
