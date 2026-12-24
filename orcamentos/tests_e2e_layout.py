"""Defeitos de layout que as medidas de rolagem, fonte e alvo não pegam (job `e2e`)."""

import re

import pytest

from catalogo.models import CategoriaItem, ItemCatalogo
from clientes.models import Cliente
from orcamentos.conftest import entrar

CELULAR = {"width": 390, "height": 844}
SEM_ACENTO = re.compile(
    r"^(Cep|Cpf|Numero|Email|Observacoes|Contato responsavel|Dados bancarios)\b|padrao|rodape",
    re.IGNORECASE,
)


@pytest.mark.e2e
def test_lista_do_inicio_no_celular_nao_espreme_o_nome(
    live_server, page, client, cenario, sem_aceite
):
    user, _orcamento = cenario
    page.set_viewport_size(CELULAR)
    entrar(page, live_server, user, client)
    page.goto(f"{live_server.url}/orcamentos/")
    linha = page.locator(".inicio .lista tbody tr").first
    caixa = linha.bounding_box()
    nome = linha.locator(".c-nm").bounding_box()
    acoes = linha.locator(".acoes [data-menu-botao]").bounding_box()
    valor = linha.locator(".c-v").bounding_box()
    assert nome["width"] >= caixa["width"] - 60
    # O menu fica no canto direito, e o valor alinha com a borda da linha.
    assert acoes["x"] + acoes["width"] >= caixa["x"] + caixa["width"] - 1
    assert valor["x"] + valor["width"] == pytest.approx(caixa["x"] + caixa["width"], abs=1)
    assert linha.locator(".c-v").evaluate("el => getComputedStyle(el).paddingRight") == "0px"


@pytest.mark.e2e
@pytest.mark.parametrize("rota", ["/clientes/", "/catalogo/itens/?sort=categoria"])
def test_cartao_no_celular_nao_tem_buraco_entre_as_linhas(
    live_server, page, client, cenario, sem_aceite, rota
):
    user, orcamento = cenario
    empresa = orcamento.empresa
    for n in range(2):
        Cliente.objects.create(
            nome_razao_social=f"Cliente {n}",
            email=f"c{n}@teste.local",
            telefone="(51) 3333-0000",
            empresa=empresa,
        )
        categoria, _ = CategoriaItem.objects.get_or_create(nome="Piso", empresa=empresa)
        ItemCatalogo.objects.create(
            nome=f"Item {n}", categoria=categoria, valor_unitario_padrao=10, empresa=empresa
        )
    page.set_viewport_size(CELULAR)
    entrar(page, live_server, user, client)
    page.goto(live_server.url + rota)
    alturas = page.locator(".lista tbody td:not(.acoes):not(.c-nm):visible").evaluate_all(
        "els => els.map(el => el.getBoundingClientRect().height)"
    )
    assert alturas
    assert max(alturas) <= 48, alturas


@pytest.mark.e2e
def test_lupa_da_janela_de_item_fica_no_meio_do_campo(
    live_server, page, client, cenario, sem_aceite
):
    user, orcamento = cenario
    entrar(page, live_server, user, client)
    page.goto(f"{live_server.url}/orcamentos/{orcamento.pk}/editar/")
    page.locator("[data-open-item-modal]:visible").first.click()
    campo = page.locator("#item-modal-content [data-catalog-search]")
    campo.wait_for()
    lupa = page.locator("#item-modal-content .bu .i").bounding_box()
    caixa = campo.bounding_box()
    assert lupa["y"] + lupa["height"] / 2 == pytest.approx(caixa["y"] + caixa["height"] / 2, abs=2)


@pytest.mark.e2e
@pytest.mark.parametrize("rota", ["/clientes/novo/", "/relatorios/empresa/"])
def test_rotulos_com_acento_e_sigla(live_server, page, client, cenario, sem_aceite, rota):
    user, _orcamento = cenario
    user.perfil = "admin"
    user.save()
    entrar(page, live_server, user, client)
    page.goto(live_server.url + rota)
    rotulos = [r.strip() for r in page.locator("main label").all_inner_texts()]
    assert rotulos
    errados = [r for r in rotulos if SEM_ACENTO.search(r) and not re.match(r"CPF|CEP", r)]
    assert not errados, errados
