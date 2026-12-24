"""PDF da proposta (orçamento) e do memorial descritivo."""

from __future__ import annotations

from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import (
    CondPageBreak,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from . import conteudo as c
from . import conteudo_orcamento as co
from .pdf_estilo import (
    AZUL,
    LARGURA_UTIL,
    LINHA,
    LINHA_FORTE,
    MARGEM_X,
    PAINEL,
    STATUS_CORES,
    TINTA,
    cabecalho_empresa,
    desenhar_rodape,
    estilos,
    faixa_de_dados,
    registrar_fontes,
    texto,
)

NBSP = "&nbsp;"


def _sem_quebra(valor: str) -> str:
    """Troca espaços por espaço inquebrável (valores e quantidades numa linha só)."""
    return valor.replace(" ", NBSP)


def _documento(buffer, titulo: str, autor: str) -> SimpleDocTemplate:
    return SimpleDocTemplate(
        buffer,
        leftMargin=MARGEM_X,
        rightMargin=MARGEM_X,
        topMargin=14 * mm,
        bottomMargin=20 * mm,
        title=titulo,
        author=autor,
        pageCompression=0,
    )


def _secao(titulo: str, est):
    return Paragraph(titulo.upper(), est["secao"])


def _selo_status(alerta: c.StatusRelatorio, est):
    fundo, cor = STATUS_CORES.get(alerta.nivel, STATUS_CORES["info"])
    hexa = cor.hexval()[2:]
    selo = Table(
        [
            [
                Paragraph(
                    f"<font color='#{hexa}'><b>{texto(alerta.titulo)}</b></font> · {texto(alerta.detalhe)}",
                    est["pequeno"],
                )
            ]
        ],
        colWidths=[LARGURA_UTIL],
    )
    selo.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), fundo),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("ROUNDEDCORNERS", [4, 4, 4, 4]),
            ]
        )
    )
    return selo


# Colunas da tabela de itens: nome ocupa o que sobra; números nunca quebram.
_COLUNAS = (8 * mm, None, 26 * mm, 27 * mm, 29 * mm)


def _larguras():
    fixas = sum(w for w in _COLUNAS if w)
    return [w if w else LARGURA_UTIL - fixas for w in _COLUNAS]


def _linha_item(linha: co.LinhaItem, est) -> list:
    celula_item = [Paragraph(texto(linha.nome), est["celula_nome"])]
    if linha.detalhe:
        detalhe = "<br/>".join(texto(d) for d in linha.detalhe)
        celula_item.append(Paragraph(detalhe, est["celula_detalhe"]))
    quantidade = f"{linha.quantidade}{NBSP}{texto(linha.unidade)}"
    return [
        Paragraph(str(linha.numero), est["celula_detalhe"]),
        celula_item,
        Paragraph(quantidade, est["celula_num"]),
        Paragraph(_sem_quebra(linha.valor_unitario), est["celula_num"]),
        Paragraph(_sem_quebra(linha.subtotal), est["celula_num_forte"]),
    ]


def _linha_categoria(grupo: co.GrupoItens, est) -> list:
    return [
        "",
        Paragraph(
            f"<font color='{grupo.cor}'>●</font>{NBSP}{NBSP}{texto(grupo.nome)}",
            est["categoria"],
        ),
        "",
        "",
        Paragraph(grupo.subtotal, est["celula_num_forte"]),
    ]


def _tabela_itens(proposta: co.ConteudoOrcamento, est):
    cabeca = [
        Paragraph("#", est["cabeca"]),
        Paragraph("ITEM", est["cabeca"]),
        Paragraph("QUANTIDADE", est["cabeca_num"]),
        Paragraph("VALOR UNIT.", est["cabeca_num"]),
        Paragraph("SUBTOTAL", est["cabeca_num"]),
    ]
    linhas = [cabeca]
    estilo = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (0, -1), 0),
        ("RIGHTPADDING", (-1, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LINEBELOW", (0, 0), (-1, 0), 0.8, LINHA_FORTE),
    ]
    for grupo in proposta.grupos:
        if proposta.com_cabecalho_de_categoria:
            idx = len(linhas)
            linhas.append(_linha_categoria(grupo, est))
            estilo += [
                ("SPAN", (1, idx), (3, idx)),
                ("BACKGROUND", (0, idx), (-1, idx), PAINEL),
                ("TOPPADDING", (0, idx), (-1, idx), 5),
                ("BOTTOMPADDING", (0, idx), (-1, idx), 5),
                ("LEFTPADDING", (0, idx), (0, idx), 4),
                ("RIGHTPADDING", (-1, idx), (-1, idx), 4),
                ("NOSPLIT", (0, idx), (-1, idx + 1)),
            ]
        for item in grupo.itens:
            linhas.append(_linha_item(item, est))
            estilo.append(("LINEBELOW", (0, len(linhas) - 1), (-1, len(linhas) - 1), 0.4, LINHA))
    tabela = Table(linhas, colWidths=_larguras(), repeatRows=1)
    tabela.setStyle(TableStyle(estilo))
    return tabela


def _conta(proposta: co.ConteudoOrcamento, est):
    linhas = [
        [
            Paragraph(texto(linha.rotulo), est["conta_rotulo"]),
            Paragraph(
                f"{'− ' if linha.sinal == '-' else '+ ' if linha.sinal == '+' else ''}"
                f"{_sem_quebra(linha.valor)}",
                est["conta_valor"],
            ),
        ]
        for linha in proposta.conta
    ]
    linhas.append(
        [
            Paragraph("Total", est["total_rotulo"]),
            Paragraph(_sem_quebra(proposta.total), est["total_valor"]),
        ]
    )
    largura = 100 * mm
    tabela = Table(linhas, colWidths=[largura * 0.4, largura * 0.6], hAlign="RIGHT")
    n = len(linhas) - 1
    tabela.setStyle(
        TableStyle(
            [
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("VALIGN", (0, n), (-1, n), "BOTTOM"),
                ("LINEABOVE", (0, n), (-1, n), 1.4, TINTA),
                ("TOPPADDING", (0, n), (-1, n), 9),
            ]
        )
    )
    return tabela


def _blocos_texto(secoes: list[c.SecaoTexto], est):
    blocos = []
    for secao in secoes:
        blocos.append(
            KeepTogether([_secao(secao.titulo, est), Paragraph(texto(secao.texto), est["corpo"])])
        )
    return blocos


def gerar_pdf_orcamento(orcamento, configuracao, alerta_status: c.StatusRelatorio) -> bytes:
    registrar_fontes()
    est = estilos()
    buffer = BytesIO()
    proposta = co.montar_orcamento(orcamento, configuracao, alerta_status)
    doc = _documento(buffer, f"Orçamento {orcamento.numero}", proposta.empresa)

    story = [
        cabecalho_empresa(configuracao, est, proposta.contato),
        Spacer(1, 18),
        Paragraph(f"{proposta.rotulo.upper()} · {texto(proposta.numero)}", est["rotulo"]),
        Spacer(1, 4),
        Paragraph(texto(proposta.titulo), est["titulo"]),
    ]
    if proposta.selo:
        story += [Spacer(1, 8), _selo_status(proposta.selo, est)]
    story.append(Spacer(1, 12))

    story.append(faixa_de_dados([(f.rotulo, f.valor) for f in proposta.faixa], est))
    if proposta.evento:
        story += [Spacer(1, 2), _lista_campos(proposta.evento, est, largura_rotulo=32 * mm)]

    if proposta.apresentacao:
        story += [
            _secao("Apresentação", est),
            Paragraph(texto(proposta.apresentacao), est["corpo"]),
        ]

    story += [_secao("Itens", est), _tabela_itens(proposta, est), Spacer(1, 14)]
    story.append(KeepTogether([_conta(proposta, est)]))
    story += _blocos_texto(proposta.secoes, est)

    if proposta.rodape:
        story += [Spacer(1, 18), Paragraph(texto(proposta.rodape), est["pequeno"])]

    desenhar = desenhar_rodape(f"Orçamento {orcamento.numero}", proposta.empresa)
    doc.build(story, onFirstPage=desenhar, onLaterPages=desenhar)
    return buffer.getvalue()


# ---------------------------------------------------------------- memorial


def _lista_campos(campos: list[c.Campo], est, largura_rotulo=46 * mm):
    linhas = [
        [
            Paragraph(texto(campo.rotulo), est["pequeno"]),
            Paragraph(texto(campo.valor), est["corpo"]),
        ]
        for campo in campos
    ]
    tabela = Table(linhas, colWidths=[largura_rotulo, LARGURA_UTIL - largura_rotulo])
    tabela.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("LINEBELOW", (0, 0), (-1, -1), 0.4, LINHA),
            ]
        )
    )
    return tabela


def _categorias_memorial(categorias, est) -> list:
    story: list = []
    for grupo in categorias:
        cor = grupo["categoria_cor"] or "#94A3B8"
        titulo = Paragraph(
            f"<font color='{cor}'>●</font>{NBSP}{NBSP}{texto(grupo['categoria_nome'])}",
            est["corpo_forte"],
        )
        cabeca = Table(
            [[titulo, Paragraph(c.formatar_moeda(grupo["subtotal"]), est["celula_num_forte"])]],
            colWidths=[LARGURA_UTIL - 40 * mm, 40 * mm],
        )
        cabeca.setStyle(
            TableStyle(
                [
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ("LINEBELOW", (0, 0), (-1, 0), 0.8, LINHA_FORTE),
                ]
            )
        )
        itens = [
            Paragraph(texto(c.linha_item_memorial(item)), est["lista"], bulletText="–")
            for item in grupo["itens"]
        ]
        story += [
            CondPageBreak(30 * mm),
            Spacer(1, 14),
            KeepTogether([cabeca, Spacer(1, 6), *itens[:2]]),
            *itens[2:],
        ]
    return story


def _assinatura(linhas: list[str], est):
    bloco: list = [Spacer(1, 36)]
    traco = Table([[""]], colWidths=[70 * mm], hAlign="LEFT")
    traco.setStyle(TableStyle([("LINEABOVE", (0, 0), (-1, -1), 0.8, TINTA)]))
    bloco.append(traco)
    bloco.append(Paragraph(texto(linhas[0]), est["corpo_forte"]))
    bloco += [Paragraph(texto(p), est["pequeno"]) for p in linhas[1:]]
    return KeepTogether(bloco)


def gerar_pdf_memorial_descritivo(orcamento, configuracao) -> bytes:
    registrar_fontes()
    est = estilos()
    buffer = BytesIO()
    folha = co.montar_folha_memorial(orcamento, configuracao)
    empresa = folha.empresa
    doc = _documento(buffer, f"Memorial Descritivo {orcamento.numero}", empresa)
    memorial = folha.memorial

    story = [
        cabecalho_empresa(configuracao, est, folha.contato),
        Spacer(1, 18),
        Paragraph(f"{folha.rotulo.upper()} · {texto(folha.numero)}", est["rotulo"]),
        Spacer(1, 4),
        Paragraph(texto(folha.titulo), est["titulo"]),
        Spacer(1, 4),
        Paragraph(texto(memorial.local_data), est["subtitulo"]),
        Spacer(1, 12),
        _lista_campos(memorial.cabecalho, est, largura_rotulo=32 * mm),
    ]
    story += [
        Spacer(1, 14),
        Paragraph(texto(memorial.saudacao), est["corpo"]),
        Spacer(1, 4),
        Paragraph(texto(memorial.introducao), est["corpo"]),
    ]

    story += _categorias_memorial(memorial.categorias, est)

    if memorial.financeiro:
        story += [
            CondPageBreak(40 * mm),
            _secao("Condições comerciais", est),
            _lista_campos(memorial.financeiro, est),
        ]
    story += _blocos_texto(memorial.secoes, est)
    if memorial.contrato:
        story += [
            CondPageBreak(40 * mm),
            _secao("Dados para contrato", est),
            _lista_campos(memorial.contrato, est),
        ]

    if memorial.assinatura:
        story.append(_assinatura(memorial.assinatura, est))

    desenhar = desenhar_rodape(f"Memorial descritivo {orcamento.numero}", empresa)
    doc.build(story, onFirstPage=desenhar, onLaterPages=desenhar)
    return buffer.getvalue()


__all__ = ["AZUL", "colors", "gerar_pdf_memorial_descritivo", "gerar_pdf_orcamento"]
