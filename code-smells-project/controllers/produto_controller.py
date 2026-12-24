"""Casos de uso de produtos."""
import logging

from controllers._validacao import eh_numero
from database.connection import transacao
from errors import NotFoundError, ValidationError
from models import produto as produto_model

logger = logging.getLogger(__name__)

_OBRIGATORIOS = (("nome", "Nome"), ("preco", "Preço"), ("estoque", "Estoque"))


def _validar(dados, criacao):
    """Mesma ordem e mensagens da versão original. A criação aplica regras
    de tamanho do nome e categoria que a atualização nunca aplicou."""
    if not dados:
        raise ValidationError("Dados inválidos")
    campos = dados if isinstance(dados, dict) else {}
    for campo, rotulo in _OBRIGATORIOS:
        if campo not in campos:
            raise ValidationError(rotulo + " é obrigatório")

    nome = campos["nome"]
    descricao = campos.get("descricao", "")
    preco = campos["preco"]
    estoque = campos["estoque"]
    categoria = campos.get("categoria", produto_model.CATEGORIA_PADRAO)

    if not eh_numero(preco):
        raise ValidationError("Preço deve ser numérico")
    if preco < 0:
        raise ValidationError("Preço não pode ser negativo")
    if not eh_numero(estoque):
        raise ValidationError("Estoque deve ser numérico")
    if estoque < 0:
        raise ValidationError("Estoque não pode ser negativo")
    if not isinstance(nome, str):
        raise ValidationError("Nome deve ser texto")
    if criacao:
        if len(nome) < produto_model.NOME_MIN:
            raise ValidationError("Nome muito curto")
        if len(nome) > produto_model.NOME_MAX:
            raise ValidationError("Nome muito longo")
        if categoria not in produto_model.CATEGORIAS_VALIDAS:
            raise ValidationError(
                "Categoria inválida. Válidas: " + str(list(produto_model.CATEGORIAS_VALIDAS))
            )
    if not isinstance(descricao, str):
        raise ValidationError("Descrição deve ser texto")
    if not isinstance(categoria, str):
        raise ValidationError("Categoria deve ser texto")
    return nome, descricao, preco, estoque, categoria


def _parse_preco(args, nome):
    valor = args.get(nome)
    if not valor:
        return valor
    try:
        return float(valor)
    except ValueError:
        raise ValidationError(nome + " deve ser numérico") from None


def listar(db):
    produtos = produto_model.listar(db)
    logger.info("Listando %d produtos", len(produtos))
    return {"dados": produtos, "sucesso": True}, 200


def detalhar(db, produto_id):
    produto = produto_model.buscar_por_id(db, produto_id)
    if not produto:
        raise NotFoundError("Produto não encontrado", sucesso=False)
    return {"dados": produto, "sucesso": True}, 200


def buscar(db, args):
    termo = args.get("q", "")
    categoria = args.get("categoria")
    preco_min = _parse_preco(args, "preco_min")
    preco_max = _parse_preco(args, "preco_max")
    resultados = produto_model.buscar(db, termo, categoria, preco_min, preco_max)
    return {"dados": resultados, "total": len(resultados), "sucesso": True}, 200


def criar(db, dados):
    nome, descricao, preco, estoque, categoria = _validar(dados, criacao=True)
    with transacao(db):
        produto_id = produto_model.criar(db, nome, descricao, preco, estoque, categoria)
    logger.info("Produto criado com ID: %s", produto_id)
    return {"dados": {"id": produto_id}, "sucesso": True, "mensagem": "Produto criado"}, 201


def atualizar(db, produto_id, dados):
    if not produto_model.buscar_por_id(db, produto_id):
        raise NotFoundError("Produto não encontrado")
    nome, descricao, preco, estoque, categoria = _validar(dados, criacao=False)
    with transacao(db):
        produto_model.atualizar(db, produto_id, nome, descricao, preco, estoque, categoria)
    return {"sucesso": True, "mensagem": "Produto atualizado"}, 200


def deletar(db, produto_id):
    if not produto_model.buscar_por_id(db, produto_id):
        raise NotFoundError("Produto não encontrado")
    with transacao(db):
        produto_model.deletar(db, produto_id)
    logger.info("Produto %s deletado", produto_id)
    return {"sucesso": True, "mensagem": "Produto deletado"}, 200
