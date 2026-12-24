/*
 * Novo orçamento: o seletor "Do memorial" / "Em branco" e a folha ao lado.
 *
 * As duas formas estão no HTML. Sem JavaScript, as duas aparecem e o seletor
 * fica escondido; com ele, só a escolhida. A folha repete o título digitado
 * (sempre por textContent: é texto do usuário).
 */
(() => {
  "use strict";

  const raiz = document.querySelector("[data-abas]");
  if (!raiz) return;
  const lista = raiz.querySelector("[data-abas-lista]");
  const abas = lista ? Array.from(lista.querySelectorAll("[data-aba-alvo]")) : [];
  const titulo = raiz.querySelector("[data-previa-titulo]");
  const texto = raiz.querySelector("[data-previa-texto]");
  const campoTitulo = raiz.querySelector("[data-aba-painel='branco'] input[name='titulo']");

  const atualizarFolha = (nome) => {
    const digitado = nome === "branco" && campoTitulo ? campoTitulo.value.trim() : "";
    titulo.textContent = digitado || titulo.dataset.vazio;
    texto.textContent = texto.dataset[nome] || texto.dataset.branco;
  };

  const ativar = (nome, foco = false) => {
    abas.forEach((aba) => {
      const ativa = aba.dataset.abaAlvo === nome;
      aba.setAttribute("aria-selected", String(ativa));
      aba.tabIndex = ativa ? 0 : -1;
      raiz.querySelector(`[data-aba-painel='${aba.dataset.abaAlvo}']`).hidden = !ativa;
      if (ativa && foco) aba.focus();
    });
    atualizarFolha(nome);
  };

  if (abas.length) {
    lista.hidden = false;
    const inicial = abas.find((aba) => aba.getAttribute("aria-selected") === "true") || abas[0];
    ativar(inicial.dataset.abaAlvo);
    lista.addEventListener("click", (evento) => {
      const aba = evento.target.closest("[data-aba-alvo]");
      if (aba) ativar(aba.dataset.abaAlvo);
    });
    lista.addEventListener("keydown", (evento) => {
      if (evento.key !== "ArrowRight" && evento.key !== "ArrowLeft") return;
      evento.preventDefault();
      const atual = abas.findIndex((aba) => aba.getAttribute("aria-selected") === "true");
      const proxima = abas[(atual + (evento.key === "ArrowRight" ? 1 : -1) + abas.length) % abas.length];
      ativar(proxima.dataset.abaAlvo, true);
    });
  } else {
    atualizarFolha("branco");
  }

  campoTitulo?.addEventListener("input", () => {
    const aberta = abas.find((aba) => aba.getAttribute("aria-selected") === "true");
    atualizarFolha(aberta ? aberta.dataset.abaAlvo : "branco");
  });
})();
