"""Opções do relatório num navegador de verdade (job `e2e`).

A view grava as oito opções a cada envio e a que não vier vira falsa. Estes
testes provam que mexer numa aba nunca apaga a outra: com JavaScript (envio
ao marcar, cliques rápidos, falha de rede) e sem ele (botão "Salvar opções").
"""

import pytest

from orcamentos.conftest import entrar

ORCAMENTO = (
    "mostrar_ajustes_no_relatorio",
    "mostrar_descricao_inicial_no_relatorio",
    "mostrar_observacoes_gerais_no_relatorio",
    "mostrar_rodape_institucional_no_relatorio",
)
MEMORIAL = (
    "mostrar_contatos_evento_no_memorial",
    "mostrar_financeiro_no_memorial",
    "mostrar_dados_contratuais_no_memorial",
    "mostrar_informacoes_complementares_no_memorial",
)
SALVAS = "() => document.querySelector('[data-opcoes-status]').textContent.includes('salvas')"


def marcar_tudo(orcamento):
    for campo in ORCAMENTO + MEMORIAL:
        setattr(orcamento, campo, True)
    orcamento.save()


def gravadas(orcamento):
    orcamento.refresh_from_db()
    return {campo: getattr(orcamento, campo) for campo in ORCAMENTO + MEMORIAL}


def abrir(page, live_server, orcamento, aba=""):
    page.goto(f"{live_server.url}/relatorios/orcamentos/{orcamento.pk}/{aba}")


@pytest.mark.e2e
def test_mudar_no_orcamento_preserva_o_memorial_e_o_contrario(
    live_server, page, client, cenario, sem_aceite
):
    user, orcamento = cenario
    marcar_tudo(orcamento)
    entrar(page, live_server, user, client)
    erros = []
    page.on("pageerror", lambda erro: erros.append(str(erro)))

    abrir(page, live_server, orcamento)
    assert page.locator("#painel-rel-memorial").is_hidden()
    page.get_by_label("Mostrar descrição inicial").uncheck()
    page.wait_for_function(SALVAS)
    page.reload()
    estado = gravadas(orcamento)
    assert estado.pop("mostrar_descricao_inicial_no_relatorio") is False
    assert all(estado.values()), estado
    assert not page.get_by_label("Mostrar descrição inicial").is_checked()

    page.get_by_role("tab", name="Memorial").click()
    assert page.locator("#painel-rel-orcamento").is_hidden()
    page.get_by_label("Mostrar dados contratuais").uncheck()
    page.wait_for_function(SALVAS)
    page.reload()
    estado = gravadas(orcamento)
    assert estado.pop("mostrar_dados_contratuais_no_memorial") is False
    assert estado.pop("mostrar_descricao_inicial_no_relatorio") is False
    assert all(estado.values()), estado
    assert not erros, erros


@pytest.mark.e2e
def test_dois_cliques_rapidos_terminam_no_estado_da_tela(
    live_server, page, client, cenario, sem_aceite
):
    user, orcamento = cenario
    marcar_tudo(orcamento)
    entrar(page, live_server, user, client)
    abrir(page, live_server, orcamento)

    pedidos = []
    page.on("request", lambda pedido: pedidos.append(pedido.method))
    # Três cliques na mesma volta do JavaScript: o primeiro envio ainda está
    # no ar quando chegam os outros dois.
    page.evaluate(
        """() => {
          const caixa = document.querySelector("[name='mostrar_rodape_institucional_no_relatorio']");
          caixa.click(); caixa.click(); caixa.click();
        }"""
    )
    page.wait_for_function(SALVAS)
    page.wait_for_load_state("networkidle")

    estado = gravadas(orcamento)
    assert estado.pop("mostrar_rodape_institucional_no_relatorio") is False
    assert all(estado.values()), estado
    # Um envio por vez: o do primeiro clique e um só com o último estado.
    assert pedidos.count("POST") == 2, pedidos


@pytest.mark.e2e
def test_falha_ao_salvar_avisa_e_nao_finge_que_salvou(
    live_server, page, client, cenario, sem_aceite
):
    user, orcamento = cenario
    marcar_tudo(orcamento)
    entrar(page, live_server, user, client)
    abrir(page, live_server, orcamento)
    page.route(
        "**/relatorios/orcamentos/*/",
        lambda rota: (
            rota.fulfill(status=500, body="erro")
            if rota.request.method == "POST"
            else rota.continue_()
        ),
    )

    page.get_by_label("Mostrar descrição inicial").uncheck()
    page.wait_for_function(
        "() => document.querySelector('[data-opcoes-status]').textContent.includes('Não foi possível')"
    )
    assert page.get_by_role("button", name="Salvar opções").is_visible()
    assert gravadas(orcamento)["mostrar_descricao_inicial_no_relatorio"] is True


@pytest.mark.e2e
def test_sem_javascript_salvar_por_uma_aba_preserva_a_outra(
    live_server, browser, client, cenario, sem_aceite
):
    user, orcamento = cenario
    marcar_tudo(orcamento)
    contexto = browser.new_context(java_script_enabled=False)
    pagina = contexto.new_page()
    entrar(pagina, live_server, user, client)
    abrir(pagina, live_server, orcamento)

    # Sem JavaScript as duas abas ficam à mostra e o botão salva tudo.
    assert pagina.locator("#painel-rel-memorial").is_visible()
    pagina.get_by_label("Mostrar observações gerais no PDF e no memorial").uncheck()
    pagina.get_by_role("button", name="Salvar opções").click()
    pagina.wait_for_load_state()

    estado = gravadas(orcamento)
    assert estado.pop("mostrar_observacoes_gerais_no_relatorio") is False
    assert all(estado.values()), estado
    contexto.close()
