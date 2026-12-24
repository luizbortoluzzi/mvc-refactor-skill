"""Casos de uso de pedidos."""
from controllers._validacao import como_id, eh_numero
from database.connection import transacao
from errors import RegraNegocioError, ValidationError
from models import pedido as pedido_model
from services import notificacao_service, pedido_service


def _validar_itens(itens):
    if not isinstance(itens, list):
        raise ValidationError("Item de pedido inválido", sucesso=False)
    validados = []
    for item in itens:
        if not isinstance(item, dict):
            raise ValidationError("Item de pedido inválido", sucesso=False)
        produto_id = como_id(item.get("produto_id"))
        quantidade = item.get("quantidade")
        if produto_id is None or not eh_numero(quantidade):
            raise ValidationError("Item de pedido inválido", sucesso=False)
        validados.append({
            "produto_id": produto_id,
            "quantidade": quantidade,
            "rotulo": str(item["produto_id"]),
        })
    return validados


def criar(db, dados):
    if not dados or not isinstance(dados, dict):
        raise ValidationError("Dados inválidos")
    usuario_id = dados.get("usuario_id")
    itens = dados.get("itens", [])
    if not usuario_id:
        raise ValidationError("Usuario ID é obrigatório")
    if not itens:
        raise ValidationError("Pedido deve ter pelo menos 1 item")
    usuario_id = como_id(usuario_id)
    if usuario_id is None:
        raise ValidationError("Usuario ID inválido")
    itens = _validar_itens(itens)

    try:
        resultado = pedido_service.criar_pedido(db, usuario_id, itens)
    except RegraNegocioError as exc:
        return {"erro": exc.message, "sucesso": False}, 400

    notificacao_service.pedido_criado(resultado["pedido_id"], usuario_id)
    return {"dados": resultado, "sucesso": True, "mensagem": "Pedido criado com sucesso"}, 201


def listar(db):
    return {"dados": pedido_model.listar(db), "sucesso": True}, 200


def listar_por_usuario(db, usuario_id):
    return {"dados": pedido_model.listar_por_usuario(db, usuario_id), "sucesso": True}, 200


def atualizar_status(db, pedido_id, dados):
    if not isinstance(dados, dict):
        raise ValidationError("Dados inválidos")
    novo_status = dados.get("status", "")
    if novo_status not in pedido_model.STATUS_VALIDOS:
        raise ValidationError("Status inválido")
    with transacao(db):
        pedido_model.atualizar_status(db, pedido_id, novo_status)
    # Contrato preservado: responde 200 mesmo se o pedido não existir (ver README).
    notificacao_service.status_alterado(pedido_id, novo_status)
    return {"sucesso": True, "mensagem": "Status atualizado"}, 200
