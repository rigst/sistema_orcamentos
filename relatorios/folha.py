"""Tela de relatórios: as opções do documento e a folha que mostra o resultado.

As oito opções são gravadas juntas a cada envio, e a que não vier no POST
vira falsa (é assim que uma caixa desmarcada chega). Por isso a tela manda as
oito num formulário só, das duas abas, mesmo quando o usuário mexe numa.
"""

from __future__ import annotations

from django.http import JsonResponse
from django.template.loader import render_to_string

from .conteudo import obter_alerta_status
from .conteudo_orcamento import montar_folha_memorial, montar_orcamento

OPCOES_ORCAMENTO = (
    ("mostrar_ajustes_no_relatorio", "Mostrar descontos e acréscimos"),
    ("mostrar_descricao_inicial_no_relatorio", "Mostrar descrição inicial"),
    ("mostrar_observacoes_gerais_no_relatorio", "Mostrar observações gerais no PDF e no memorial"),
    ("mostrar_rodape_institucional_no_relatorio", "Mostrar rodapé institucional"),
)
OPCOES_MEMORIAL = (
    ("mostrar_contatos_evento_no_memorial", "Mostrar contatos do evento"),
    ("mostrar_financeiro_no_memorial", "Mostrar informações financeiras"),
    ("mostrar_dados_contratuais_no_memorial", "Mostrar dados contratuais"),
    ("mostrar_informacoes_complementares_no_memorial", "Mostrar informações complementares"),
)
CAMPOS_OPCOES = [nome for nome, _ in OPCOES_ORCAMENTO + OPCOES_MEMORIAL]


def salvar_opcoes(orcamento, dados) -> None:
    for campo in CAMPOS_OPCOES:
        setattr(orcamento, campo, dados.get(campo) == "on")
    orcamento.save(update_fields=[*CAMPOS_OPCOES, "atualizado_em"])


def opcoes_marcadas(orcamento, opcoes):
    """[(nome, rótulo, marcada)] para desenhar as caixas de uma aba."""
    return [(nome, rotulo, getattr(orcamento, nome)) for nome, rotulo in opcoes]


def contexto_folhas(orcamento, configuracao) -> dict:
    return {
        "proposta": montar_orcamento(orcamento, configuracao, obter_alerta_status(orcamento)),
        "memorial": montar_folha_memorial(orcamento, configuracao),
    }


def resposta_folhas(request, orcamento, configuracao) -> JsonResponse:
    """As duas folhas refeitas depois de salvar, para a tela trocar sem recarregar."""
    contexto = {**contexto_folhas(orcamento, configuracao), "configuracao": configuracao}
    return JsonResponse(
        {
            "salvo": True,
            "folha_orcamento": render_to_string(
                "relatorios/partials/folha_orcamento.html", contexto, request=request
            ),
            "folha_memorial": render_to_string(
                "relatorios/partials/folha_memorial.html", contexto, request=request
            ),
        }
    )
