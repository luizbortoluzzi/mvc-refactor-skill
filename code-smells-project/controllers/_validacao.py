"""Verificações de tipo compartilhadas pelos controllers."""


def eh_numero(valor):
    # bool é aceito como na versão original (SQLite o grava como 0/1)
    return isinstance(valor, (int, float))


def como_id(valor):
    """int, ou string só com dígitos convertida para int; None se inválido."""
    if isinstance(valor, int):
        return int(valor)
    if isinstance(valor, str) and valor.isdigit():
        return int(valor)
    return None
