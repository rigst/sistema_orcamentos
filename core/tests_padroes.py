"""Padrões de componente: toda tela usa a mesma anatomia de tabela, formulário
e cabeçalho. Os testes varrem os templates para não nascer exceção nova."""

import re
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

from core.identificacao import PALETA_IDENTIFICACAO, cor_por_id, iniciais_de

TEMPLATES = Path(settings.BASE_DIR) / "templates"


def _templates():
    return sorted(TEMPLATES.rglob("*.html"))


def _com_includes(texto: str, nivel: int = 3) -> str:
    """O template com os parciais que ele inclui, e os que esses incluem."""
    if nivel == 0:
        return texto
    incluidos = re.findall(r'{% include "([^"]+)"', texto)
    return texto + "".join(
        _com_includes((TEMPLATES / nome).read_text(), nivel - 1) for nome in incluidos
    )


class IdentificacaoTests(SimpleTestCase):
    def test_iniciais(self):
        self.assertEqual(iniciais_de("Expointer pavilhão 3"), "EP")
        self.assertEqual(iniciais_de("Festival"), "FE")
        self.assertEqual(iniciais_de("2026 - Mostra Casa Cor"), "MC")
        self.assertEqual(iniciais_de("   "), "#")
        self.assertEqual(iniciais_de("ação social"), "AS")

    def test_cor_fixa_pelo_id(self):
        self.assertEqual(cor_por_id(3), cor_por_id(3 + len(PALETA_IDENTIFICACAO)))
        self.assertEqual(cor_por_id(None), PALETA_IDENTIFICACAO[0])


class TabelasTests(SimpleTestCase):
    """Listas continuam `table` com cabeçalho; no celular o CSS as desenha
    como cartão (`.lista`). A única outra tabela é a da folha da proposta,
    que reproduz o PDF."""

    FOLHAS = frozenset({"relatorios/partials/folha_orcamento.html", "partials/folha_branco.html"})

    def test_toda_tabela_de_dados_e_lista_com_cabecalho(self):
        for arquivo in _templates():
            nome = str(arquivo.relative_to(TEMPLATES))
            texto = arquivo.read_text()
            for tabela in re.finditer(r"<table\b[^>]*>", texto):
                with self.subTest(arquivo=nome):
                    if nome in self.FOLHAS:
                        continue
                    self.assertIn('class="lista"', tabela.group(0))
                    depois = texto[tabela.end() :].lstrip()
                    self.assertTrue(depois.startswith("<thead"), nome)
                    self.assertIn("<th", depois.split("</thead>")[0])

    def test_toda_lista_tem_coluna_principal_para_o_cartao(self):
        for arquivo in _templates():
            texto = _com_includes(arquivo.read_text())
            if '<table class="lista"' not in texto:
                continue
            with self.subTest(arquivo=str(arquivo.relative_to(TEMPLATES))):
                self.assertRegex(texto, r'class="[^"]*\b(c-nm|nm)\b')

    def test_sem_alternador_tabela_cards(self):
        base = (TEMPLATES / "base.html").read_text()
        self.assertNotIn("orca-list-view", base)
        self.assertNotIn("cards-mode", base)


class FormulariosTests(SimpleTestCase):
    def test_formulario_nao_fica_dentro_de_caixa(self):
        caixa_em_volta = re.compile(r'<div class="(?:ds-card|form-panel)[^"]*">\s*<form\b')
        for arquivo in _templates():
            with self.subTest(arquivo=str(arquivo.relative_to(TEMPLATES))):
                self.assertIsNone(caixa_em_volta.search(arquivo.read_text()))

    def test_sem_subtitulo_antigo_de_barra(self):
        for arquivo in _templates():
            with self.subTest(arquivo=str(arquivo.relative_to(TEMPLATES))):
                self.assertNotIn("form-subhead", arquivo.read_text())

    def test_acoes_de_formulario_usam_o_rodape_padrao(self):
        for nome in (
            "catalogo/item_form.html",
            "catalogo/categoria_form.html",
            "clientes/form.html",
            "relatorios/configuracao_form.html",
            "catalogo/importar_excel.html",
            "orcamentos/item_inline_form.html",
        ):
            with self.subTest(arquivo=nome):
                # O rodapé do kit: linha fina, voltar à esquerda, ação à direita.
                self.assertIn('class="pe"', (TEMPLATES / nome).read_text())
