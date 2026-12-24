"""Acesso a dados de usuários. A senha nunca sai deste módulo."""
from security import hash_senha, verificar_senha

TIPO_PADRAO = "cliente"

CAMPOS_PUBLICOS = ("id", "nome", "email", "tipo", "criado_em")
CAMPOS_LOGIN = ("id", "nome", "email", "tipo")


def serializar(row, campos=CAMPOS_PUBLICOS):
    return {campo: row[campo] for campo in campos}


def listar(db):
    return [serializar(row) for row in db.execute("SELECT * FROM usuarios")]


def buscar_por_id(db, usuario_id):
    row = db.execute("SELECT * FROM usuarios WHERE id = ?", (usuario_id,)).fetchone()
    return serializar(row) if row else None


def criar(db, nome, email, senha, tipo=TIPO_PADRAO):
    cur = db.execute(
        "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
        (nome, email, hash_senha(senha), tipo),
    )
    return cur.lastrowid


def autenticar(db, email, senha):
    """Primeiro usuário com o email e a senha informados, ou None."""
    for row in db.execute("SELECT * FROM usuarios WHERE email = ? ORDER BY id", (email,)):
        if verificar_senha(row["senha"], senha):
            return serializar(row, CAMPOS_LOGIN)
    return None


def contar(db):
    return db.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0]
