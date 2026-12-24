"""Caso de uso do relatório de vendas."""
from services import relatorio_service


def vendas(db):
    return {"dados": relatorio_service.relatorio_vendas(db), "sucesso": True}, 200
