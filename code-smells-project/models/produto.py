"""Acesso a dados de produtos. Recebe a conexão; não confirma transações."""

CATEGORIAS_VALIDAS = ("informatica", "moveis", "vestuario", "geral", "eletronicos", "livros")
CATEGORIA_PADRAO = "geral"
NOME_MIN = 2
NOME_MAX = 200

CAMPOS = ("id", "nome", "descricao", "preco", "estoque", "categoria", "ativo", "criado_em")


def serializar(row):
    return {campo: row[campo] for campo in CAMPOS}


def listar(db):
    return [serializar(row) for row in db.execute("SELECT * FROM produtos")]


def buscar_por_id(db, produto_id):
    row = db.execute("SELECT * FROM produtos WHERE id = ?", (produto_id,)).fetchone()
    return serializar(row) if row else None


def buscar(db, termo=None, categoria=None, preco_min=None, preco_max=None):
    filtros, params = [], []
    if termo:
        filtros.append("(nome LIKE ? OR descricao LIKE ?)")
        params.extend(("%" + termo + "%", "%" + termo + "%"))
    if categoria:
        filtros.append("categoria = ?")
        params.append(categoria)
    if preco_min:
        filtros.append("preco >= ?")
        params.append(preco_min)
    if preco_max:
        filtros.append("preco <= ?")
        params.append(preco_max)
    where = " WHERE " + " AND ".join(filtros) if filtros else ""
    return [serializar(row) for row in db.execute("SELECT * FROM produtos" + where, params)]


def criar(db, nome, descricao, preco, estoque, categoria):
    cur = db.execute(
        "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
        (nome, descricao, preco, estoque, categoria),
    )
    return cur.lastrowid


def atualizar(db, produto_id, nome, descricao, preco, estoque, categoria):
    db.execute(
        "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ? WHERE id = ?",
        (nome, descricao, preco, estoque, categoria, produto_id),
    )


def deletar(db, produto_id):
    db.execute("DELETE FROM produtos WHERE id = ?", (produto_id,))


def buscar_para_venda(db, produto_id):
    """Linha crua com nome, preço e estoque, usada na criação de pedido."""
    return db.execute(
        "SELECT id, nome, preco, estoque FROM produtos WHERE id = ?", (produto_id,)
    ).fetchone()


def baixar_estoque(db, produto_id, quantidade):
    """Decrementa só se houver estoque. Devolve False se não havia."""
    cur = db.execute(
        "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
        (quantidade, produto_id, quantidade),
    )
    return cur.rowcount > 0


def contar(db):
    return db.execute("SELECT COUNT(*) FROM produtos").fetchone()[0]
