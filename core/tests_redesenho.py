"""Regras do redesenho que valem para o app inteiro.

- Os orçamentos, clientes, empresa, e-mails e leituras da IA das telas do kit
  são fictícios: nada deles entra em template ou estático.
- Os textos legais não mudam (o hash é gravado no aceite).
- O prazo do link de senha sai do settings.
- 403, 404 e 500 sem menu; a 500 renderiza sem contexto.
- Cada tela abre para administrador, para quem edita e para quem só vê, e
  quem só vê não recebe nada que crie, edite ou mude status.
"""

from datetime import date
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.template.loader import render_to_string
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from catalogo.models import CategoriaItem, ItemCatalogo
from clientes.models import Cliente
from core.models import Empresa
from core.testing import SENHA_TESTE
from legal import documentos_io
from legal.utils import calcular_sha256
from orcamentos.forms import titulo_em_uma_linha
from orcamentos.models import ItemOrcamento, Orcamento

BASE = Path(settings.BASE_DIR)

# Textos de exemplo das telas do kit de redesenho. Nenhum pode aparecer no app.
TEXTOS_DO_KIT = (
    "Cooperativa Exemplo",
    "Empresa Exemplo",
    "Associação Exemplo",
    "Município Exemplo",
    "Empresa Fictícia",
    "Fulana de Exemplo",
    "feira agrícola",
    "25.007,80",
    "Lounge para congresso",
    "Palco e tenda de inverno",
    "Estande para feira do livro",
    "Tablado elevado com carpete grafite",
    "Painel octanorm",
    "Televisor de 55 polegadas",
    "memorial-lote-",
    "planta-baixa.dwg",
    "ORC-2026-0004",
    "CAT-ITEM-0004",
    "Porto Alegre/RS",
)
EXTENSOES_DE_TEXTO = {".html", ".txt", ".css", ".js", ".svg", ".json"}

# sha256 do corpo de cada documento publicado (o que fica gravado no aceite).
HASH_LEGAL = {
    "privacidade/1.0.md": "faefd7235540028ba88b8de87641160c6b1645669e4d3ab4b7a390a995d5610a",
    "privacidade/1.1.md": "aa6afb1ab4850c084f6f12f80693362c42df890e61d9cbabb9ef2170a582fa8e",
    "termos/1.0.md": "415f7743e376b1cb903a504314edf5e3857f10cbda969ed55f15351376877fc6",
}


class SemDadosDoKitTests(SimpleTestCase):
    def test_templates_e_estaticos_nao_trazem_os_exemplos_do_kit(self):
        for pasta in ("templates", "static"):
            for arquivo in sorted((BASE / pasta).rglob("*")):
                if arquivo.suffix not in EXTENSOES_DE_TEXTO:
                    continue
                texto = arquivo.read_text(encoding="utf-8").lower()
                for exemplo in TEXTOS_DO_KIT:
                    with self.subTest(arquivo=str(arquivo.relative_to(BASE)), exemplo=exemplo):
                        self.assertNotIn(exemplo.lower(), texto)


class TextosLegaisTests(SimpleTestCase):
    def test_o_hash_de_cada_texto_legal_nao_mudou(self):
        pasta = BASE / "legal" / "documentos"
        achados = {
            str(arquivo.relative_to(pasta)): calcular_sha256(documentos_io.ler(arquivo)[1])
            for arquivo in sorted(pasta.rglob("*.md"))
        }
        self.assertEqual(achados, HASH_LEGAL)


class TituloEmUmaLinhaTests(SimpleTestCase):
    def test_quebra_de_linha_vira_espaco(self):
        self.assertEqual(titulo_em_uma_linha("Estande\r\n  na feira\n"), "Estande na feira")
        self.assertEqual(titulo_em_uma_linha("\n\n"), Orcamento.TITULO_GENERICO)


class PaginasDeErroTests(TestCase):
    def test_500_renderiza_sem_contexto_e_sem_tag(self):
        html = render_to_string("500.html")
        self.assertIn("Algo deu errado", html)
        self.assertIn("/static/css/orcamentos.css", html)
        self.assertNotIn("{%", html)
        self.assertNotIn("<aside", html)

    def test_403_e_404_sem_menu_mesmo_com_sessao(self):
        usuario = get_user_model().objects.create_user(
            username="erro", password=SENHA_TESTE, perfil="visualizador"
        )
        self.client.force_login(usuario)
        resposta = self.client.get("/nao-existe-mesmo/")
        self.assertEqual(resposta.status_code, 404)
        self.assertContains(resposta, "Página não encontrada", status_code=404)
        self.assertNotContains(resposta, "<aside", status_code=404)
        resposta = self.client.get(reverse("orcamentos:novo"))
        self.assertEqual(resposta.status_code, 403)
        self.assertNotContains(resposta, "<aside", status_code=403)


class PrazoDoLinkDeSenhaTests(TestCase):
    @override_settings(PASSWORD_RESET_TIMEOUT=3600)
    def test_prazo_vem_do_settings(self):
        resposta = self.client.get(reverse("senha_enviada"))
        self.assertContains(resposta, "vale por 1 hora ")
        self.assertNotContains(resposta, "2 horas")

    @override_settings(PASSWORD_RESET_TIMEOUT=90 * 60)
    def test_prazo_em_minutos_quando_nao_fecha_a_hora(self):
        self.assertContains(self.client.get(reverse("senha_enviada")), "vale por 90 minutos")


class TelasPorPerfilTests(TestCase):
    """Cada tela abre para os três perfis, com o que cada um pode fazer."""

    def setUp(self):
        self.grupo = Group.objects.create(name="Empresa Perfis")
        Empresa.objects.get_or_create(grupo=self.grupo, defaults={"nome": "Empresa Perfis"})
        self.usuarios = {}
        for perfil in ("admin", "orcamentista", "visualizador"):
            usuario = get_user_model().objects.create_user(
                username=f"u_{perfil}", password=SENHA_TESTE, perfil=perfil
            )
            usuario.groups.add(self.grupo)
            self.usuarios[perfil] = usuario
        criador = self.usuarios["orcamentista"]
        self.cliente = Cliente.objects.create(empresa=self.grupo, nome_razao_social="Cliente P")
        self.orcamento = Orcamento.objects.create(
            empresa=self.grupo,
            cliente=self.cliente,
            titulo="Orçamento dos perfis",
            data_emissao=date(2026, 12, 1),
            criado_por=criador,
            atualizado_por=criador,
        )
        categoria = CategoriaItem.objects.create(empresa=self.grupo, nome="Categoria P")
        self.item_catalogo = ItemCatalogo.objects.create(
            empresa=self.grupo,
            categoria=categoria,
            nome="Item P",
            unidade_medida="un",
            valor_unitario_padrao=10,
        )
        self.item = ItemOrcamento.objects.create(
            orcamento=self.orcamento,
            item_catalogo=self.item_catalogo,
            nome="Item P",
            quantidade=1,
            valor_unitario=10,
            ordem=1,
        )
        self.categoria = categoria

    def telas(self):
        o, i = self.orcamento.pk, self.item.pk
        return {
            # url: capacidade que a view exige
            reverse("orcamentos:lista"): "pode_visualizar_orcamentos",
            reverse("orcamentos:lista") + "?q=nada": "pode_visualizar_orcamentos",
            reverse("orcamentos:novo"): "pode_gerenciar_orcamentos",
            reverse("orcamentos:criar"): "pode_gerenciar_orcamentos",
            reverse("orcamentos:editar", args=[o]): "pode_visualizar_orcamentos",
            reverse("orcamentos:visualizar", args=[o]): "pode_visualizar_orcamentos",
            reverse("orcamentos:excluir", args=[o]): "pode_gerenciar_orcamentos",
            reverse("orcamentos:item_excluir", args=[o, i]): "pode_gerenciar_orcamentos",
            reverse("relatorios:orcamento_central", args=[o]): "pode_visualizar_orcamentos",
            reverse("relatorios:minha_empresa"): "pode_visualizar_relatorios",
            reverse("catalogo:item_lista"): "pode_visualizar_catalogo",
            reverse("catalogo:item_lista") + "?sort=categoria": "pode_visualizar_catalogo",
            reverse("catalogo:item_criar"): "pode_gerenciar_catalogo",
            reverse("catalogo:item_visualizar", args=[self.item_catalogo.pk]): (
                "pode_visualizar_catalogo"
            ),
            reverse(
                "catalogo:item_editar", args=[self.item_catalogo.pk]
            ): "pode_gerenciar_catalogo",
            reverse("catalogo:categoria_criar"): "pode_gerenciar_catalogo",
            reverse("catalogo:categoria_editar", args=[self.categoria.pk]): (
                "pode_gerenciar_catalogo"
            ),
            reverse("catalogo:item_importar_excel"): "pode_gerenciar_catalogo",
            reverse("clientes:lista"): "pode_visualizar_clientes",
            reverse("clientes:criar"): "pode_gerenciar_clientes",
            reverse("clientes:visualizar", args=[self.cliente.pk]): "pode_visualizar_clientes",
            reverse("clientes:editar", args=[self.cliente.pk]): "pode_gerenciar_clientes",
            reverse("clientes:excluir", args=[self.cliente.pk]): "pode_gerenciar_clientes",
            reverse("legal:meus_aceites"): None,
        }

    @override_settings(MIDDLEWARE=[m for m in settings.MIDDLEWARE if not m.startswith("legal.")])
    def test_cada_tela_responde_conforme_o_perfil(self):
        for perfil, usuario in self.usuarios.items():
            self.client.force_login(usuario)
            for url, capacidade in self.telas().items():
                esperado = 200 if capacidade is None or getattr(usuario, capacidade) else 403
                with self.subTest(perfil=perfil, url=url):
                    self.assertEqual(self.client.get(url).status_code, esperado)

    @override_settings(MIDDLEWARE=[m for m in settings.MIDDLEWARE if not m.startswith("legal.")])
    def test_quem_so_visualiza_nao_recebe_acao_de_criar_editar_ou_status(self):
        self.client.force_login(self.usuarios["visualizador"])
        o = self.orcamento.pk
        proibidos = {
            reverse("orcamentos:lista"): [reverse("orcamentos:novo"), "/status/", "Duplicar"],
            reverse("orcamentos:editar", args=[o]): [
                "data-autosave",
                "data-open-item-modal",
                "/status/",
                "Importar memorial",
            ],
            reverse("relatorios:orcamento_central", args=[o]): ['type="checkbox"'],
            reverse("catalogo:item_lista"): [reverse("catalogo:item_criar"), "Importar Excel"],
            reverse("clientes:lista"): [reverse("clientes:criar"), "Inativar"],
        }
        for url, textos in proibidos.items():
            conteudo = self.client.get(url).content.decode()
            for texto in textos:
                with self.subTest(url=url, texto=texto):
                    self.assertNotIn(texto, conteudo)
