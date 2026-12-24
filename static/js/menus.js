/*
 * Menus de ação (…) e de status.
 *
 * Marcação: um [data-menu] com o botão [data-menu-botao] e a lista
 * [data-menu-lista] (hidden). Abre por clique ou teclado (Enter, espaço ou
 * seta para baixo), as setas andam entre as opções, Esc fecha e devolve o
 * foco ao botão, clique fora fecha. Perto do fim da tela, abre para cima.
 *
 * Sem JavaScript o botão não faz nada, e por isso as mesmas ações existem em
 * outro lugar (a página do orçamento, do item ou do cliente).
 */
(() => {
  "use strict";

  let aberto = null;

  const opcoes = (menu) =>
    Array.from(menu.querySelectorAll("[data-menu-lista] a, [data-menu-lista] button:not(:disabled)"));

  const fechar = ({ foco = false } = {}) => {
    if (!aberto) return;
    const menu = aberto;
    aberto = null;
    const botao = menu.querySelector("[data-menu-botao]");
    menu.querySelector("[data-menu-lista]").hidden = true;
    botao.setAttribute("aria-expanded", "false");
    if (foco) botao.focus();
  };

  // Abre para cima quando não cabe embaixo: a última linha da lista, ou a
  // linha que está no rodapé da janela.
  const posicionar = (lista) => {
    lista.classList.remove("cima");
    const caixa = lista.getBoundingClientRect();
    const linha = lista.closest("tr");
    const ultima = linha && !linha.nextElementSibling && linha.parentElement.children.length > 2;
    if (ultima || caixa.bottom > window.innerHeight - 8) lista.classList.add("cima");
  };

  const abrir = (menu, { focarPrimeira = false } = {}) => {
    if (aberto && aberto !== menu) fechar();
    const lista = menu.querySelector("[data-menu-lista]");
    lista.hidden = false;
    menu.querySelector("[data-menu-botao]").setAttribute("aria-expanded", "true");
    aberto = menu;
    posicionar(lista);
    if (focarPrimeira) opcoes(menu)[0]?.focus();
  };

  document.addEventListener("click", (evento) => {
    const botao = evento.target.closest("[data-menu-botao]");
    if (botao) {
      const menu = botao.closest("[data-menu]");
      if (aberto === menu) fechar();
      else abrir(menu, { focarPrimeira: evento.detail === 0 });
      return;
    }
    if (aberto && !aberto.contains(evento.target)) fechar();
  });

  const andar = (menu, passo) => {
    const itens = opcoes(menu);
    if (!itens.length) return;
    const atual = itens.indexOf(document.activeElement);
    const proximo = atual === -1 ? 0 : (atual + passo + itens.length) % itens.length;
    itens[proximo].focus();
  };

  document.addEventListener("keydown", (evento) => {
    const botao = evento.target.closest?.("[data-menu-botao]");
    if (botao && evento.key === "ArrowDown") {
      evento.preventDefault();
      abrir(botao.closest("[data-menu]"), { focarPrimeira: true });
      return;
    }
    if (!aberto) return;
    if (evento.key === "Escape") {
      evento.preventDefault();
      fechar({ foco: true });
    } else if (evento.key === "ArrowDown" || evento.key === "ArrowUp") {
      evento.preventDefault();
      andar(aberto, evento.key === "ArrowDown" ? 1 : -1);
    } else if (evento.key === "Tab") {
      // Sair do menu com Tab fecha, sem roubar o foco.
      requestAnimationFrame(() => {
        if (aberto && !aberto.contains(document.activeElement)) fechar();
      });
    }
  });
})();
