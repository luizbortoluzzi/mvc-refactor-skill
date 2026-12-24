"""Dados de exemplo para desenvolvimento e migração de senhas legadas."""
import logging

from security import eh_hash, hash_senha

logger = logging.getLogger(__name__)

PRODUTOS_EXEMPLO = (
    ("Notebook Gamer", "Notebook potente para jogos", 5999.99, 10, "informatica"),
    ("Mouse Wireless", "Mouse sem fio ergonômico", 89.90, 50, "informatica"),
    ("Teclado Mecânico", "Teclado mecânico RGB", 299.90, 30, "informatica"),
    ("Monitor 27''", "Monitor 27 polegadas 144hz", 1899.90, 15, "informatica"),
    ("Headset Gamer", "Headset com microfone", 199.90, 25, "informatica"),
    ("Cadeira Gamer", "Cadeira ergonômica", 1299.90, 8, "moveis"),
    ("Webcam HD", "Webcam 1080p", 249.90, 20, "informatica"),
    ("Hub USB", "Hub USB 3.0 7 portas", 79.90, 40, "informatica"),
    ("SSD 1TB", "SSD NVMe 1TB", 449.90, 35, "informatica"),
    ("Camiseta Dev", "Camiseta estampa código", 59.90, 100, "vestuario"),
)

# Usuários fictícios de desenvolvimento. O seed só roda com SEED_DB ativo
# (padrão: ligado fora de produção).
USUARIOS_EXEMPLO = (
    ("Admin", "admin@loja.com", "admin123", "admin"),
    ("João Silva", "joao@email.com", "123456", "cliente"),
    ("Maria Santos", "maria@email.com", "senha123", "cliente"),
)


def popular_se_vazio(conn):
    if conn.execute("SELECT COUNT(*) FROM produtos").fetchone()[0] > 0:
        return
    conn.executemany(
        "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
        PRODUTOS_EXEMPLO,
    )
    conn.executemany(
        "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
        [(nome, email, hash_senha(senha), tipo) for nome, email, senha, tipo in USUARIOS_EXEMPLO],
    )
    logger.info("Banco populado com dados de exemplo")


def migrar_senhas_texto_puro(conn):
    """Converte senhas gravadas em texto puro pela versão antiga para hash."""
    linhas = conn.execute("SELECT id, senha FROM usuarios").fetchall()
    legadas = [(hash_senha(str(row["senha"])), row["id"]) for row in linhas
               if row["senha"] is not None and not eh_hash(row["senha"])]
    if legadas:
        conn.executemany("UPDATE usuarios SET senha = ? WHERE id = ?", legadas)
        logger.info("%d senha(s) em texto puro migrada(s) para hash", len(legadas))
