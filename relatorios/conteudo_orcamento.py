"""A proposta e o memorial já montados, na ordem em que o PDF os desenha.

O PDF (`pdf.py`) e a folha da tela de relatórios (e a do início) leem daqui:
o que entra, com que texto e em que ordem é decidido uma vez só. As regras
de cada pedaço continuam em `conteudo.py`; este módulo só junta as peças na
sequência do documento.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field, replace

from core.formatting import formatar_decimal_br

from . import conteudo as c

COR_SEM_CATEGORIA = "#94A3B8"

# Os quatro dados da faixa de cima do PDF. A folha do início mostra só os três
# primeiros (o total já está escrito ao lado, em destaque).
QUANTOS_NA_FAIXA_CURTA = 3


@dataclass
class LinhaItem:
    numero: int
    nome: str
    detalhe: list[str]
    quantidade: str
    unidade: str
    valor_unitario: str
    subtotal: str


@dataclass
class GrupoItens:
    nome: str
    cor: str
    subtotal: str
    itens: list[LinhaItem]


@dataclass
class ConteudoOrcamento:
    empresa: str
    contato: list[str]
    rotulo: str
    numero: str
    titulo: str
    selo: c.StatusRelatorio | None
    faixa: list[c.Campo]
    evento: list[c.Campo]
    apresentacao: str
    grupos: list[GrupoItens]
    conta: list[c.LinhaConta]
    total: str
    secoes: list[c.SecaoTexto] = field(default_factory=list)
    rodape: str = ""

    @property
    def com_cabecalho_de_categoria(self) -> bool:
        """Com uma categoria só, o PDF não repete o nome dela na tabela."""
        return len(self.grupos) > 1

    @property
    def faixa_curta(self) -> list[c.Campo]:
        return self.faixa[:QUANTOS_NA_FAIXA_CURTA]


def _linha_item(numero: int, item, mostrar_ajustes: bool) -> LinhaItem:
    detalhe = []
    if item.codigo_item:
        detalhe.append(item.codigo_item)
    descricao = (item.descricao or "").strip()
    if descricao and descricao != item.nome:
        detalhe.append(descricao)
    if mostrar_ajustes:
        detalhe += c.ajustes_do_item(item)
    return LinhaItem(
        numero=numero,
        nome=item.nome,
        detalhe=detalhe,
        quantidade=formatar_decimal_br(item.quantidade),
        unidade=c.unidade_curta(item),
        valor_unitario=c.formatar_moeda(item.valor_unitario),
        subtotal=c.formatar_moeda(item.subtotal),
    )


def _grupos(orcamento) -> list[GrupoItens]:
    grupos = []
    numero = 0
    for grupo in orcamento.subtotais_por_categoria():
        linhas = []
        for item in grupo["itens"]:
            numero += 1
            linhas.append(_linha_item(numero, item, orcamento.mostrar_ajustes_no_relatorio))
        grupos.append(
            GrupoItens(
                nome=grupo["categoria_nome"],
                cor=grupo["categoria_cor"] or COR_SEM_CATEGORIA,
                subtotal=c.formatar_moeda(grupo["subtotal"]),
                itens=linhas,
            )
        )
    return grupos


def _selo(orcamento, alerta: c.StatusRelatorio) -> c.StatusRelatorio | None:
    """Rascunho, em elaboração, rejeitado e cancelado saem com o aviso."""
    return None if orcamento.status in ("aprovado", "enviado") else alerta


def montar_orcamento(orcamento, configuracao, alerta: c.StatusRelatorio) -> ConteudoOrcamento:
    faixa = [
        c.Campo("Cliente", orcamento.cliente_exibicao),
        c.Campo("Emissão", c.formatar_data(orcamento.data_emissao)),
        c.Campo("Validade", c.validade_texto(orcamento, configuracao) or "-"),
        c.Campo("Total", c.formatar_moeda(orcamento.total_final)),
    ]
    evento = [
        c.Campo(rotulo, valor)
        for rotulo, valor in (
            ("Evento", orcamento.evento_nome),
            ("Data e local", c.linha_data_local(orcamento)),
            ("Estande", orcamento.evento_estande),
            ("Área", orcamento.evento_area),
        )
        if valor
    ]
    apresentacao = ""
    if orcamento.mostrar_descricao_inicial_no_relatorio and orcamento.descricao_inicial:
        apresentacao = orcamento.descricao_inicial
    return ConteudoOrcamento(
        empresa=c.nome_empresa(configuracao),
        contato=c.contato_empresa(configuracao),
        rotulo="Proposta comercial",
        numero=orcamento.numero,
        titulo=orcamento.titulo,
        selo=_selo(orcamento, alerta),
        faixa=faixa,
        evento=evento,
        apresentacao=apresentacao,
        grupos=_grupos(orcamento),
        conta=c.linhas_da_conta(orcamento),
        total=c.formatar_moeda(orcamento.total_final),
        secoes=c.secoes_finais_orcamento(orcamento),
        rodape=c.rodape_institucional(orcamento, configuracao),
    )


def resumir(proposta: ConteudoOrcamento, limite: int) -> ConteudoOrcamento:
    """Só os primeiros `limite` itens, com as categorias deles (folha do início)."""
    grupos = []
    restantes = limite
    for grupo in proposta.grupos:
        if restantes <= 0:
            break
        grupos.append(replace(grupo, itens=grupo.itens[:restantes]))
        restantes -= len(grupo.itens)
    resumo = copy.copy(proposta)
    resumo.grupos = grupos
    return resumo


# ---------------------------------------------------------------- memorial


@dataclass
class GrupoMemorial:
    nome: str
    cor: str
    subtotal: str
    linhas: list[str]


@dataclass
class ConteudoFolhaMemorial:
    empresa: str
    contato: list[str]
    rotulo: str
    numero: str
    titulo: str
    memorial: c.ConteudoMemorial
    categorias: list[GrupoMemorial]


def titulo_memorial(orcamento) -> str:
    return orcamento.evento_nome or orcamento.titulo


def montar_folha_memorial(orcamento, configuracao) -> ConteudoFolhaMemorial:
    memorial = c.montar_memorial(orcamento, configuracao)
    categorias = [
        GrupoMemorial(
            nome=grupo["categoria_nome"],
            cor=grupo["categoria_cor"] or COR_SEM_CATEGORIA,
            subtotal=c.formatar_moeda(grupo["subtotal"]),
            linhas=[c.linha_item_memorial(item) for item in grupo["itens"]],
        )
        for grupo in memorial.categorias
    ]
    return ConteudoFolhaMemorial(
        empresa=c.nome_empresa(configuracao),
        contato=c.contato_empresa(configuracao),
        rotulo="Memorial descritivo",
        numero=orcamento.numero,
        titulo=titulo_memorial(orcamento),
        memorial=memorial,
        categorias=categorias,
    )
