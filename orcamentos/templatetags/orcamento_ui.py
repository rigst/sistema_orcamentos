"""Textos e escolhas de tela do orçamento que não cabem bem no template."""

from decimal import Decimal

from django import template
from django.forms import Textarea

from core.formatting import formatar_decimal_br

register = template.Library()

# Campos de uma linha que ocupam a largura toda (o resto vai em duas colunas).
CAMPOS_LARGOS = {
    "titulo",
    "cliente",
    "evento_nome",
    "evento_email",
    "contrato_razao_social",
    "contrato_endereco",
    "contrato_email",
}

# Transições que viram o botão principal do editor, e o texto dele.
ACOES_PRINCIPAIS = {"enviado": "Marcar como enviado", "aprovado": "Aprovar"}


@register.filter
def campo_largo(campo) -> bool:
    return isinstance(campo.field.widget, Textarea) or campo.name in CAMPOS_LARGOS


def _percentual(valor: Decimal) -> str:
    texto = formatar_decimal_br(valor)
    return texto.removesuffix(",00")


def _ajuste(nome: str, valor, percentual) -> str:
    if percentual and not valor:
        return f"{_percentual(percentual)}% de {nome}"
    return nome


@register.filter
def rotulo_total(orcamento) -> str:
    """ "Total com 5% de desconto", "Total com acréscimo"; com os dois, só "Total"."""
    desconto = orcamento.desconto_global_valor or orcamento.desconto_global_percentual
    acrescimo = orcamento.acrescimo_global_valor or orcamento.acrescimo_global_percentual
    if desconto and not acrescimo:
        return "Total com " + _ajuste(
            "desconto", orcamento.desconto_global_valor, orcamento.desconto_global_percentual
        )
    if acrescimo and not desconto:
        return "Total com " + _ajuste(
            "acréscimo", orcamento.acrescimo_global_valor, orcamento.acrescimo_global_percentual
        )
    return "Total"


@register.filter
def campos_com_erro(campos) -> bool:
    """Algum dos campos escondidos voltou com erro (a janela mostra num aviso)."""
    return any(campo.errors for campo in campos)


@register.filter
def percentual_curto(valor) -> str:
    return _percentual(valor or Decimal("0"))


@register.filter
def acao_principal(transicoes):
    """(status, texto do botão) da transição que vira botão, ou None."""
    for status, _rotulo in transicoes or []:
        if status in ACOES_PRINCIPAIS:
            return (status, ACOES_PRINCIPAIS[status])
    return None


@register.filter
def unidade_curta(item) -> str:
    from relatorios.conteudo import unidade_curta as curta

    return curta(item)
