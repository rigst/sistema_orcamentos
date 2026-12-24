/*
 * Tela de relatórios: abas Orçamento e Memorial e opções que salvam sozinhas.
 *
 * As abas só escondem (hidden) o que não está em uso: as oito caixas continuam
 * no mesmo formulário, e cada envio leva as oito, porque a view grava todas e
 * a que não vier vira falsa.
 *
 * Um envio por vez. Se o usuário marcar outra caixa enquanto um envio está no
 * ar, o próximo sai quando ele voltar, já com o estado da tela inteira naquele
 * momento: o último estado é o que fica gravado. A folha ao lado só é trocada
 * pela resposta do último envio. Se falhar, a tela avisa e o botão "Salvar
 * opções" volta a aparecer.
 */
(() => {
  "use strict";

  const raiz = document.querySelector("[data-relatorios]");
  if (!raiz) return;

  const abas = Array.from(raiz.querySelectorAll("[data-aba-rel]"));
  const nomes = abas.map((aba) => aba.dataset.abaRel);

  const ativar = (nome, { foco = false } = {}) => {
    if (!nomes.includes(nome)) nome = nomes[0];
    abas.forEach((aba) => {
      const ativa = aba.dataset.abaRel === nome;
      aba.setAttribute("aria-selected", String(ativa));
      aba.tabIndex = ativa ? 0 : -1;
      if (ativa && foco) aba.focus();
    });
    const alternar = (seletor, atributo) => {
      document.querySelectorAll(seletor).forEach((el) => {
        el.hidden = el.dataset[atributo] !== nome;
      });
    };
    alternar("[data-painel-rel]", "painelRel");
    alternar("[data-baixar]", "baixar");
    alternar("[data-folha]", "folha");
    history.replaceState(null, "", nome === nomes[0] ? location.pathname : `#${nome}`);
  };

  raiz.addEventListener("click", (evento) => {
    const aba = evento.target.closest("[data-aba-rel]");
    if (aba) ativar(aba.dataset.abaRel);
  });
  raiz.querySelector("[role='tablist']").addEventListener("keydown", (evento) => {
    if (evento.key !== "ArrowRight" && evento.key !== "ArrowLeft") return;
    evento.preventDefault();
    const atual = abas.findIndex((aba) => aba.getAttribute("aria-selected") === "true");
    const passo = evento.key === "ArrowRight" ? 1 : -1;
    ativar(nomes[(atual + passo + nomes.length) % nomes.length], { foco: true });
  });
  ativar(location.hash.slice(1));

  const form = raiz.querySelector("[data-opcoes-relatorio]");
  if (!form) return;
  const status = form.querySelector("[data-opcoes-status]");
  const botao = form.querySelector("[data-opcoes-salvar]");
  botao.hidden = true;

  let emVoo = false;
  let pendente = false;

  const mostrar = (texto, erro = false) => {
    status.textContent = texto;
    status.classList.toggle("er", erro);
    status.classList.toggle("t2", !erro);
  };

  const trocarFolhas = (dados) => {
    raiz.querySelector("[data-folha='orcamento']").innerHTML = dados.folha_orcamento;
    raiz.querySelector("[data-folha='memorial']").innerHTML = dados.folha_memorial;
  };

  const enviar = async () => {
    if (emVoo) {
      pendente = true;
      return;
    }
    emVoo = true;
    mostrar("Salvando…");
    try {
      const resposta = await fetch(form.action || location.pathname, {
        method: "POST",
        headers: { "X-Requested-With": "XMLHttpRequest" },
        body: new FormData(form),
        credentials: "same-origin",
      });
      const dados = await resposta.json().catch(() => ({}));
      if (!resposta.ok || !dados.salvo) throw new Error(String(resposta.status));
      if (!pendente) {
        trocarFolhas(dados);
        mostrar("Opções salvas.");
        botao.hidden = true;
      }
    } catch (erro) {
      if (!pendente) {
        mostrar("Não foi possível salvar as opções. Tente de novo.", true);
        botao.hidden = false;
      }
    } finally {
      emVoo = false;
      if (pendente) {
        pendente = false;
        void enviar();
      }
    }
  };

  form.addEventListener("change", (evento) => {
    if (evento.target.matches("input[type='checkbox']")) void enviar();
  });
  form.addEventListener("submit", (evento) => {
    evento.preventDefault();
    void enviar();
  });
})();
