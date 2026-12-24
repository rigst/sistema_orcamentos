/*
 * Leitura do memorial em andamento: consulta a situação a cada 4 s (10 s
 * depois de uma falha) e recarrega a página quando termina, para mostrar o
 * resultado ou o erro. No resultado, "Nova categoria" mostra o campo do nome.
 */
(() => {
  "use strict";

  document.addEventListener("change", (evento) => {
    const select = evento.target.closest("[data-categoria-select]");
    const campo = select?.parentElement.querySelector("[data-categoria-nova]");
    if (!campo) return;
    campo.hidden = select.value !== "nova";
    if (!campo.hidden) campo.focus();
  });

  const regiao = document.getElementById("memorial-status");
  const url = regiao?.dataset.pollUrl;
  if (!url) return;

  const consultar = async () => {
    try {
      const resposta = await fetch(url, { headers: { "X-Requested-With": "XMLHttpRequest" } });
      if (!resposta.ok) throw new Error(String(resposta.status));
      const doc = new DOMParser().parseFromString(await resposta.text(), "text/html");
      if (!doc.querySelector("[data-memorial-andamento]")) {
        window.location.reload();
        return;
      }
      regiao.replaceChildren(...doc.body.childNodes);
      setTimeout(consultar, 4000);
    } catch (erro) {
      setTimeout(consultar, 10000);
    }
  };
  setTimeout(consultar, 4000);
})();
