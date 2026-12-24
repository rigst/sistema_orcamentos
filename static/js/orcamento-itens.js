/*
 * Janela de item do orçamento e ações da linha sem recarregar a página.
 *
 * - [data-open-item-modal] busca o formulário do item no servidor e abre a
 *   janela; Esc, o botão Fechar ou clicar fora fecham e devolvem o foco.
 * - Na janela: escolher no catálogo preenche descrição e valor, a busca filtra
 *   a lista e o subtotal do item é refeito a cada tecla (prévia; o valor que
 *   vale é o do servidor).
 * - Formulários .item-builder-form e [data-async-item-action] (duplicar,
 *   subir, descer) vão por fetch, e a resposta troca a tabela e os totais.
 */
(() => {
  "use strict";

  const veu = document.getElementById("item-modal");
  const caixa = document.getElementById("item-modal-content");
  const moeda = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
  let origem = null;

  const numero = (valor) => {
    const bruto = String(valor || "").replaceAll(/[^\d,.-]/g, "");
    // Com vírgula, o ponto é separador de milhar.
    const texto = (bruto.includes(",") ? bruto.replaceAll(".", "") : bruto).replace(",", ".");
    const lido = Number(texto);
    return Number.isFinite(lido) ? lido : 0;
  };
  const arred = (valor) => Math.round((valor + Number.EPSILON) * 100) / 100;
  const avisarDecimais = (escopo) =>
    document.dispatchEvent(new CustomEvent("codex:refresh-decimals", { detail: { scope: escopo } }));

  // ------------------------------------------------------------ dentro da janela

  const resumoDoCatalogo = (raiz) => {
    const lista = raiz.querySelector("[data-catalog-select]");
    const resumo = raiz.querySelector("[data-catalog-meta]");
    if (!lista || !resumo) return;
    const opcao = lista.options[lista.selectedIndex];
    if (!opcao?.value) {
      resumo.textContent = "";
      return;
    }
    const partes = [opcao.dataset.categoria, opcao.dataset.unidade ? `por ${opcao.dataset.unidade}` : ""];
    const antes = partes.filter(Boolean).join(", ");
    const valor = `Valor padrão ${moeda.format(numero(opcao.dataset.valor))}.`;
    resumo.textContent = antes ? `${antes}. ${valor}` : valor;
  };

  const aplicarCatalogo = (raiz) => {
    const lista = raiz.querySelector("[data-catalog-select]");
    const opcao = lista?.options[lista.selectedIndex];
    if (!opcao?.value) return;
    const form = raiz.querySelector("[data-item-form]");
    const descricao = form.querySelector("[name='descricao']");
    const valor = form.querySelector("[name='valor_unitario']");
    if (descricao) descricao.value = opcao.dataset.descricao || "";
    if (valor) valor.value = opcao.dataset.valor || "0.00";
    avisarDecimais(form);
  };

  const subtotal = (raiz) => {
    const form = raiz.querySelector("[data-item-form]");
    const saida = raiz.querySelector("[data-item-subtotal]");
    if (!form || !saida) return;
    const campo = (nome) => numero(form.querySelector(`[name='${nome}']`)?.value);
    const base = campo("quantidade") * campo("valor_unitario");
    const total =
      base - campo("desconto_valor") - arred((base * campo("desconto_percentual")) / 100) +
      campo("acrescimo_valor") + arred((base * campo("acrescimo_percentual")) / 100);
    saida.textContent = moeda.format(arred(Math.max(total, 0)));
  };

  // A busca filtra a lista; se sobrar um item só, ele já fica escolhido.
  const filtrar = (raiz) => {
    const lista = raiz.querySelector("[data-catalog-select]");
    const termo = String(raiz.querySelector("[data-catalog-search]")?.value || "").trim().toLowerCase();
    if (!lista) return;
    const visiveis = [];
    Array.from(lista.options).forEach((opcao, indice) => {
      if (indice === 0) return;
      const texto = `${opcao.dataset.codigo || ""} ${opcao.dataset.nome || ""}`.toLowerCase();
      opcao.hidden = Boolean(termo) && !texto.includes(termo);
      if (!opcao.hidden) visiveis.push(opcao);
    });
    if (termo && visiveis.length === 1 && lista.value !== visiveis[0].value) {
      lista.value = visiveis[0].value;
      aplicarCatalogo(raiz);
      resumoDoCatalogo(raiz);
      subtotal(raiz);
    }
  };

  const ligarJanela = (escopo) => {
    escopo.querySelectorAll("[data-item-builder]").forEach((raiz) => {
      if (raiz.dataset.bound === "1") return;
      raiz.dataset.bound = "1";
      raiz.querySelector("[data-item-form]")?.addEventListener("input", () => subtotal(raiz));
      raiz.querySelector("[data-catalog-select]")?.addEventListener("change", () => {
        aplicarCatalogo(raiz);
        resumoDoCatalogo(raiz);
        subtotal(raiz);
      });
      const busca = raiz.querySelector("[data-catalog-search]");
      busca?.addEventListener("input", () => filtrar(raiz));
      busca?.addEventListener("keydown", (evento) => {
        if (evento.key === "Enter") evento.preventDefault();
      });
      resumoDoCatalogo(raiz);
      subtotal(raiz);
      avisarDecimais(raiz);
    });
  };

  // ------------------------------------------------------------ abrir e fechar

  const abrir = (html) => {
    if (!veu || !caixa) return;
    caixa.innerHTML = html;
    veu.hidden = false;
    document.body.classList.add("modal-open");
    ligarJanela(caixa);
    avisarDecimais(caixa);
    caixa.querySelector("[data-catalog-search], input:not([type=hidden]), select")?.focus();
  };

  const fechar = () => {
    if (!veu || veu.hidden) return;
    veu.hidden = true;
    caixa.replaceChildren();
    document.body.classList.remove("modal-open");
    if (origem && document.contains(origem)) origem.focus();
  };

  document.addEventListener("keydown", (evento) => {
    if (evento.key === "Escape") fechar();
  });

  document.addEventListener("click", async (evento) => {
    if (evento.target.closest("[data-close-item-modal='1']") || evento.target === veu) {
      fechar();
      return;
    }
    const gatilho = evento.target.closest("[data-open-item-modal='1']");
    if (!gatilho) return;
    evento.preventDefault();
    origem = gatilho.closest("[data-menu]")?.querySelector("[data-menu-botao]") || gatilho;
    const url = gatilho.dataset.modalUrl || gatilho.getAttribute("href");
    const resposta = await fetch(url, { headers: { "X-Requested-With": "XMLHttpRequest" } });
    if (!resposta.ok) {
      window.Orcamentos?.avisar("Não foi possível abrir o item. Tente de novo.", "erro");
      return;
    }
    const dados = await resposta.json();
    if (dados.modal_html !== undefined) abrir(dados.modal_html);
  });

  // ------------------------------------------------------------ envio sem recarregar

  const trocar = (id, html) => {
    const alvo = document.getElementById(id);
    if (alvo && html !== undefined) alvo.innerHTML = html;
  };

  document.addEventListener("submit", async (evento) => {
    const form = evento.target;
    if (!form.matches(".item-builder-form, [data-async-item-action='1']")) return;
    evento.preventDefault();
    const botao = form.querySelector("button[type='submit']");
    if (botao) botao.disabled = true;
    try {
      const resposta = await fetch(form.action, {
        method: "POST",
        headers: { "X-Requested-With": "XMLHttpRequest" },
        body: new FormData(form),
      });
      if (!resposta.ok) throw new Error(String(resposta.status));
      const dados = await resposta.json();
      trocar("itens-tabela-region", dados.itens_html);
      trocar("totais-card-region", dados.totais_html);
      trocar("item-feedback-region", dados.flash_html);
      if (dados.modal_html === undefined) fechar();
      else abrir(dados.modal_html);
      form.dispatchEvent(new CustomEvent("codex:mark-clean"));
      document.dispatchEvent(new CustomEvent("orcamento:salvo", { detail: dados }));
      avisarDecimais(document);
    } catch {
      window.Orcamentos?.avisar("Não foi possível salvar o item. Tente de novo.", "erro");
    } finally {
      form.dataset.isSubmitting = "0";
      if (botao) botao.disabled = false;
    }
  });
})();
