"""Acesso a dados de pedidos e itens. Listagens com JOIN (sem N+1)."""

STATUS_PENDENTE = "pendente"
STATUS_APROVADO = "aprovado"
STATUS_ENVIADO = "enviado"
STATUS_ENTREGUE = "entregue"
STATUS_CANCELADO = "cancelado"
STATUS_VALIDOS = (STATUS_PENDENTE, STATUS_APROVADO, STATUS_ENVIADO, STATUS_ENTREGUE, STATUS_CANCELADO)

PRODUTO_DESCONHECIDO = "Desconhecido"

_SELECT_COM_ITENS = """
    SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
           i.id AS item_id, i.produto_id, i.quantidade, i.preco_unitario,
           CASE WHEN pr.id IS NULL THEN ? ELSE pr.nome END AS produto_nome
    FROM pedidos p
    LEFT JOIN itens_pedido i ON i.pedido_id = p.id
    LEFT JOIN produtos pr ON pr.id = i.produto_id
"""


def _agrupar(rows):
    pedidos = {}
    for row in rows:
        pedido = pedidos.get(row["id"])
        if pedido is None:
            pedido = pedidos[row["id"]] = {
                "id": row["id"],
                "usuario_id": row["usuario_id"],
                "status": row["status"],
                "total": row["total"],
                "criado_em": row["criado_em"],
                "itens": [],
            }
        if row["item_id"] is not None:
            pedido["itens"].append({
                "produto_id": row["produto_id"],
                "produto_nome": row["produto_nome"],
                "quantidade": row["quantidade"],
                "preco_unitario": row["preco_unitario"],
            })
    return list(pedidos.values())


def listar(db):
    rows = db.execute(_SELECT_COM_ITENS + " ORDER BY p.id, i.id", (PRODUTO_DESCONHECIDO,))
    return _agrupar(rows)


def listar_por_usuario(db, usuario_id):
    rows = db.execute(
        _SELECT_COM_ITENS + " WHERE p.usuario_id = ? ORDER BY p.id, i.id",
        (PRODUTO_DESCONHECIDO, usuario_id),
    )
    return _agrupar(rows)


def inserir(db, usuario_id, total, status=STATUS_PENDENTE):
    cur = db.execute(
        "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, ?, ?)",
        (usuario_id, status, total),
    )
    return cur.lastrowid


def inserir_item(db, pedido_id, produto_id, quantidade, preco_unitario):
    db.execute(
        "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
        (pedido_id, produto_id, quantidade, preco_unitario),
    )


def atualizar_status(db, pedido_id, status):
    """Devolve True se algum pedido foi alterado."""
    cur = db.execute("UPDATE pedidos SET status = ? WHERE id = ?", (status, pedido_id))
    return cur.rowcount > 0


def contar(db):
    return db.execute("SELECT COUNT(*) FROM pedidos").fetchone()[0]
