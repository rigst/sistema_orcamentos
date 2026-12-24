"""O topo da página inicial: a folha do orçamento mais recente.

Três casos, como no kit de redesenho:

- sem filtro e na primeira página, a folha é o primeiro de `recentes` (o
  último mexido, fora rejeitados e cancelados), com os itens dele;
- com filtro, página 2 em diante, ou quando só há rejeitado e cancelado, a
  página abre com o cabeçalho simples e a lista;
- sem nenhum orçamento na empresa, a página de boas-vindas.
"""

from __future__ import annotations

from core.tenancy import queryset_da_empresa
from relatorios.conteudo import obter_alerta_status
from relatorios.conteudo_orcamento import montar_orcamento, resumir

from .models import Orcamento

ITENS_NA_FOLHA = 6
QUANTOS_RECENTES = 4


def _recentes(user) -> list:
    return list(
        queryset_da_empresa(Orcamento.objects.select_related("cliente"), user)
        .filter(ativo=True)
        .exclude(status__in=["rejeitado", "cancelado"])
        .order_by("-atualizado_em")[:QUANTOS_RECENTES]
    )


def contexto_inicio(user, *, filtrando: bool) -> dict:
    if not queryset_da_empresa(Orcamento.objects.all(), user).exists():
        return {"inicio_vazio": True, "destaque": None, "recentes": []}
    recentes = [] if filtrando else _recentes(user)
    if not recentes:
        return {"inicio_vazio": False, "destaque": None, "recentes": []}
    destaque = recentes[0]

    from relatorios.views import obter_configuracao_do_orcamento

    configuracao = obter_configuracao_do_orcamento(destaque, user)
    proposta = montar_orcamento(destaque, configuracao, obter_alerta_status(destaque))
    return {
        "inicio_vazio": False,
        "recentes": recentes,
        "destaque": destaque,
        "destaque_editavel": user.pode_gerenciar_orcamentos and destaque.status == "rascunho",
        "destaque_folha": resumir(proposta, ITENS_NA_FOLHA),
    }
