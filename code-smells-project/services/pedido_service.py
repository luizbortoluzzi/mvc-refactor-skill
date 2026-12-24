"""Criação de pedido: valida estoque, calcula total e grava tudo em uma transação."""
from database.connection import transacao
from errors import RegraNegocioError
from models import pedido as pedido_model
from models import produto as produto_model


def _estoque_insuficiente(nome):
    return RegraNegocioError("Estoque insuficiente para " + str(nome))


def criar_pedido(db, usuario_id, itens):
    """itens: lista de dicts com produto_id (int), quantidade e rotulo (id como enviado).

    Devolve {"pedido_id", "total"}. Lança RegraNegocioError sem gravar nada.
    """
    with transacao(db):
        total = 0
        precos = []
        for item in itens:
            produto = produto_model.buscar_para_venda(db, item["produto_id"])
            if produto is None:
                raise RegraNegocioError("Produto " + item["rotulo"] + " não encontrado")
            if produto["estoque"] < item["quantidade"]:
                raise _estoque_insuficiente(produto["nome"])
            total = total + (produto["preco"] * item["quantidade"])
            precos.append((produto["preco"], produto["nome"]))

        pedido_id = pedido_model.inserir(db, usuario_id, total)
        for item, (preco, nome) in zip(itens, precos):
            pedido_model.inserir_item(db, pedido_id, item["produto_id"], item["quantidade"], preco)
            if not produto_model.baixar_estoque(db, item["produto_id"], item["quantidade"]):
                raise _estoque_insuficiente(nome)  # rollback: nada fica gravado

    return {"pedido_id": pedido_id, "total": total}
