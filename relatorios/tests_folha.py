"""A folha da tela de relatórios mostra o que o PDF mostra, na mesma ordem.

A folha e o PDF leem de `conteudo_orcamento`, mas o que se compara aqui é o
resultado: o texto que o PDF de fato desenha (cada parágrafo que o reportlab
recebe) contra o texto da folha renderizada, com e sem empresa e com cada
opção ligada e desligada. Também ficam aqui as regras do formulário das
oito opções.
"""

from __future__ import annotations

import html
import re
from contextlib import contextmanager
from datetime import date
from decimal import Decimal
from html.parser import HTMLParser
from typing import ClassVar
from unittest import mock

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.template.loader import render_to_string
from django.test import TestCase
from django.urls import reverse
from reportlab.platypus import Paragraph

from catalogo.models import CategoriaItem, ItemCatalogo
from clientes.models import Cliente
from core.models import Empresa
from core.testing import SENHA_TESTE
from orcamentos.models import ItemOrcamento, Orcamento

from . import pdf, pdf_estilo
from .conteudo import obter_alerta_status
from .folha import CAMPOS_OPCOES, OPCOES_MEMORIAL, OPCOES_ORCAMENTO, contexto_folhas
from .models import ConfiguracaoEmpresa

TAG = re.compile(r"<[^>]+>")


def normalizar(texto: str) -> str:
    texto = html.unescape(TAG.sub(" ", texto)).replace(" ", " ").replace("●", " ")
    return " ".join(texto.split())


@contextmanager
def paragrafos_do_pdf():
    """Guarda o texto de cada parágrafo que o PDF desenha, na ordem."""
    textos: list[str] = []

    class Gravador(Paragraph):
        def __init__(self, text, *args, **kwargs):
            textos.append(normalizar(str(text)))
            super().__init__(text, *args, **kwargs)

    with (
        mock.patch.object(pdf, "Paragraph", Gravador),
        mock.patch.object(pdf_estilo, "Paragraph", Gravador),
    ):
        yield textos


def em_ordem(texto: str, trechos: list[str]) -> bool:
    posicao = 0
    for trecho in trechos:
        achado = texto.find(trecho, posicao)
        if achado < 0:
            return False
        posicao = achado + len(trecho)
    return True


class CenarioRelatorio(TestCase):
    """Orçamento com tudo preenchido: duas categorias, ajustes, textos e contrato."""

    def setUp(self):
        self.grupo = Group.objects.create(name="Empresa Folha")
        Empresa.objects.get_or_create(grupo=self.grupo, defaults={"nome": "Empresa Folha"})
        self.user = get_user_model().objects.create_user(
            username="folha", password=SENHA_TESTE, perfil="orcamentista"
        )
        self.user.groups.add(self.grupo)
        self.configuracao = ConfiguracaoEmpresa.objects.create(
            empresa=self.grupo,
            nome_empresa="Montagens Teste da Folha",
            telefone="(51) 3333-4444",
            email="contato@folha.test",
            rodape_relatorio="Rodapé institucional da folha",
            assinatura_nome="Pessoa Que Assina",
        )
        cliente = Cliente.objects.create(empresa=self.grupo, nome_razao_social="Cliente da Folha")
        self.orcamento = Orcamento.objects.create(
            empresa=self.grupo,
            cliente=cliente,
            titulo="Estande da folha de teste",
            data_emissao=date(2026, 12, 1),
            evento_nome="Feira da folha",
            evento_local="Pavilhão 9",
            evento_contato="Contato do Evento",
            descricao_inicial="Apresentação escrita para a folha",
            observacoes_gerais="Observação geral escrita para a folha",
            condicoes_pagamento="Metade agora, metade depois",
            contrato_razao_social="Razão Social do Contrato",
            desconto_global_percentual=Decimal("5"),
            criado_por=self.user,
            atualizado_por=self.user,
        )
        self.criar_itens()

    def criar_itens(self):
        piso = CategoriaItem.objects.create(empresa=self.grupo, nome="Piso de teste")
        luz = CategoriaItem.objects.create(empresa=self.grupo, nome="Luz de teste")
        for ordem, (categoria, nome, qtd, valor) in enumerate(
            [(piso, "Tablado de teste", 54, 118), (luz, "Refletor de teste", 16, 85)], 1
        ):
            catalogo = ItemCatalogo.objects.create(
                empresa=self.grupo,
                categoria=categoria,
                nome=nome,
                unidade_medida="un",
                valor_unitario_padrao=valor,
            )
            ItemOrcamento.objects.create(
                orcamento=self.orcamento,
                item_catalogo=catalogo,
                nome=nome,
                quantidade=qtd,
                valor_unitario=valor,
                desconto_valor=Decimal("10") if ordem == 1 else Decimal("0"),
                ordem=ordem,
            )
        self.orcamento.refresh_from_db()
        self.orcamento.recalcular_totais()

    def opcoes(self, **valores):
        for campo in CAMPOS_OPCOES:
            setattr(self.orcamento, campo, valores.get(campo, True))
        self.orcamento.save()

    def folhas(self, configuracao):
        contexto = {**contexto_folhas(self.orcamento, configuracao), "configuracao": configuracao}
        return (
            normalizar(render_to_string("relatorios/partials/folha_orcamento.html", contexto)),
            normalizar(render_to_string("relatorios/partials/folha_memorial.html", contexto)),
        )


class FolhaIgualAoPdfTests(CenarioRelatorio):
    TRECHOS_ORCAMENTO: ClassVar[dict[str, str]] = {
        "empresa": "Montagens Teste da Folha",
        "contato": "contato@folha.test",
        "apresentacao": "Apresentação escrita para a folha",
        "observacoes": "Observação geral escrita para a folha",
        "rodape": "Rodapé institucional da folha",
        "ajuste_item": "Desconto",
    }
    TRECHOS_MEMORIAL: ClassVar[dict[str, str]] = {
        "empresa": "Montagens Teste da Folha",
        "contatos": "Contato do Evento",
        "financeiro": "Metade agora, metade depois",
        "contrato": "Razão Social do Contrato",
        "assinatura": "Pessoa Que Assina",
    }
    # O que sai sempre, na ordem do documento.
    ESQUELETO_ORCAMENTO: ClassVar[list[str]] = [
        "Estande da folha de teste",
        "Cliente da Folha",
        "Luz de teste",
        "Refletor de teste",
        "Piso de teste",
        "Tablado de teste",
        "Subtotal dos itens",
    ]
    ESQUELETO_MEMORIAL: ClassVar[list[str]] = [
        "Feira da folha",
        "Luz de teste",
        "Refletor de teste",
        "Piso de teste",
    ]

    def texto_pdf(self, gerar, *args):
        with paragrafos_do_pdf() as textos:
            gerar(*args)
        return " ".join(textos)

    def comparar(self, configuracao):
        folha_orc, folha_mem = self.folhas(configuracao)
        pdf_orc = self.texto_pdf(
            pdf.gerar_pdf_orcamento,
            self.orcamento,
            configuracao,
            obter_alerta_status(self.orcamento),
        )
        pdf_mem = self.texto_pdf(pdf.gerar_pdf_memorial_descritivo, self.orcamento, configuracao)
        for nome, (folha, documento, trechos, esqueleto) in {
            "orçamento": (folha_orc, pdf_orc, self.TRECHOS_ORCAMENTO, self.ESQUELETO_ORCAMENTO),
            "memorial": (folha_mem, pdf_mem, self.TRECHOS_MEMORIAL, self.ESQUELETO_MEMORIAL),
        }.items():
            for chave, trecho in trechos.items():
                with self.subTest(documento=nome, trecho=chave):
                    self.assertEqual(trecho in folha, trecho in documento, (trecho, folha))
            with self.subTest(documento=nome, ordem=True):
                self.assertTrue(em_ordem(documento, esqueleto), documento)
                self.assertTrue(em_ordem(folha, esqueleto), folha)
            with self.subTest(documento=nome, total=True):
                total = f"R$ {self.orcamento.total_final:.2f}".replace(".", ",")
                self.assertEqual(total in folha, total in documento)

    def test_tudo_ligado_com_e_sem_empresa(self):
        self.opcoes()
        self.comparar(self.configuracao)
        self.comparar(None)

    def test_cada_opcao_desligada_some_da_folha_e_do_pdf_juntas(self):
        for campo in CAMPOS_OPCOES:
            with self.subTest(desligada=campo):
                self.opcoes(**{campo: False})
                self.comparar(self.configuracao)
                self.comparar(None)

    def test_opcao_desligada_tira_o_trecho_dela(self):
        efeitos = {
            "mostrar_descricao_inicial_no_relatorio": (0, "Apresentação escrita para a folha"),
            "mostrar_rodape_institucional_no_relatorio": (0, "Rodapé institucional da folha"),
            "mostrar_dados_contratuais_no_memorial": (1, "Razão Social do Contrato"),
            "mostrar_financeiro_no_memorial": (1, "Metade agora, metade depois"),
        }
        for campo, (qual, trecho) in efeitos.items():
            with self.subTest(campo=campo):
                self.opcoes()
                self.assertIn(trecho, self.folhas(self.configuracao)[qual])
                self.opcoes(**{campo: False})
                self.assertNotIn(trecho, self.folhas(self.configuracao)[qual])

    def test_sem_empresa_a_folha_sai_sem_cabecalho(self):
        self.opcoes()
        orcamento, memorial = self.folhas(None)
        self.assertNotIn("Montagens Teste da Folha", orcamento)
        self.assertNotIn("Montagens Teste da Folha", memorial)


class Formularios(HTMLParser):
    """As caixas de cada <form> da página, e se alguma está desligada."""

    def __init__(self):
        super().__init__()
        self.forms: list[dict] = []
        self.dentro = False

    def handle_starttag(self, tag, attrs):
        atributos = dict(attrs)
        if tag == "form":
            self.forms.append({"id": atributos.get("id"), "caixas": [], "desligadas": []})
            self.dentro = True
        elif tag == "input" and self.dentro and atributos.get("type") == "checkbox":
            self.forms[-1]["caixas"].append(atributos.get("name"))
            if "disabled" in atributos:
                self.forms[-1]["desligadas"].append(atributos.get("name"))

    def handle_endtag(self, tag):
        if tag == "form":
            self.dentro = False


class OpcoesNoMesmoFormularioTests(CenarioRelatorio):
    def url(self):
        return reverse("relatorios:orcamento_central", args=[self.orcamento.pk])

    def test_as_oito_caixas_estao_no_mesmo_form_e_nenhuma_desligada(self):
        self.client.force_login(self.user)
        leitor = Formularios()
        leitor.feed(self.client.get(self.url()).content.decode())

        com_caixas = [f for f in leitor.forms if f["caixas"]]
        self.assertEqual(len(com_caixas), 1)
        self.assertEqual(sorted(com_caixas[0]["caixas"]), sorted(CAMPOS_OPCOES))
        self.assertEqual(com_caixas[0]["desligadas"], [])
        self.assertEqual(len(OPCOES_ORCAMENTO) + len(OPCOES_MEMORIAL), 8)

    def test_aba_escondida_nao_sai_escondida_do_servidor(self):
        # O hidden da aba entra pelo JavaScript: sem ele, as duas ficam à mostra.
        self.client.force_login(self.user)
        conteudo = self.client.get(self.url()).content.decode()
        for painel in ("painel-rel-orcamento", "painel-rel-memorial"):
            tag = re.search(rf'<div[^>]*id="{painel}"[^>]*>', conteudo).group(0)
            self.assertNotIn("hidden", tag)
        self.assertIn("Salvar opções", conteudo)

    def test_post_de_uma_aba_grava_as_oito(self):
        self.client.force_login(self.user)
        self.opcoes()
        marcadas = {nome: "on" for nome, _ in OPCOES_MEMORIAL}
        self.client.post(self.url(), marcadas)
        self.orcamento.refresh_from_db()
        for nome, _ in OPCOES_MEMORIAL:
            self.assertTrue(getattr(self.orcamento, nome))
        for nome, _ in OPCOES_ORCAMENTO:
            self.assertFalse(getattr(self.orcamento, nome))

    def test_resposta_do_envio_pelo_js_traz_as_duas_folhas(self):
        self.client.force_login(self.user)
        resposta = self.client.post(
            self.url(),
            {"mostrar_descricao_inicial_no_relatorio": "on"},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        dados = resposta.json()
        self.assertTrue(dados["salvo"])
        self.assertIn("Apresentação escrita para a folha", dados["folha_orcamento"])
        self.assertIn("Feira da folha", dados["folha_memorial"])

    def test_quem_so_visualiza_nao_ve_as_opcoes_e_o_post_da_403(self):
        leitor = get_user_model().objects.create_user(
            username="leitor_folha", password=SENHA_TESTE, perfil="visualizador"
        )
        leitor.groups.add(self.grupo)
        self.client.force_login(leitor)
        conteudo = self.client.get(self.url()).content.decode()
        self.assertNotIn('id="form-opcoes"', conteudo)
        self.assertNotIn('type="checkbox"', conteudo)
        self.assertIn("Baixar PDF", conteudo)
        self.assertEqual(self.client.post(self.url(), {}).status_code, 403)
