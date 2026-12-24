"""Hash de senha. Sem dependência nova: werkzeug já vem com o Flask."""
from werkzeug.security import check_password_hash, generate_password_hash

_PREFIXOS_HASH = ("scrypt:", "pbkdf2:")


def hash_senha(senha):
    return generate_password_hash(senha)


def verificar_senha(hash_armazenado, senha):
    if not eh_hash(hash_armazenado):
        return False
    return check_password_hash(hash_armazenado, senha)


def eh_hash(valor):
    return isinstance(valor, str) and valor.startswith(_PREFIXOS_HASH)
