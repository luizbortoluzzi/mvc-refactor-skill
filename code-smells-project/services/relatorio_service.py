"""Relatório de vendas e regra de desconto por faixa de faturamento."""
from models import relatorio as relatorio_model

# (faturamento mínimo exclusivo, percentual), da maior faixa para a menor
FAIXAS_DESCONTO = ((10000, 0.1), (5000, 0.05), (1000, 0.02))


def calcular_desconto(faturamento):
    for minimo, percentual in FAIXAS_DESCONTO:
        if faturamento > minimo:
            return faturamento * percentual
    return 0


def relatorio_vendas(db):
    dados = relatorio_model.agregados_vendas(db)
    total_pedidos = dados["total_pedidos"]
    faturamento = dados["faturamento"]
    desconto = calcular_desconto(faturamento)
    return {
        "total_pedidos": total_pedidos,
        "faturamento_bruto": round(faturamento, 2),
        "desconto_aplicavel": round(desconto, 2),
        "faturamento_liquido": round(faturamento - desconto, 2),
        "pedidos_pendentes": dados["pendentes"],
        "pedidos_aprovados": dados["aprovados"],
        "pedidos_cancelados": dados["cancelados"],
        "ticket_medio": round(faturamento / total_pedidos, 2) if total_pedidos > 0 else 0,
    }
