/*
 * O total aparece em três lugares no editor: no fechamento, no topo marinho e
 * na barra de baixo do celular. Quem atualiza é sempre o servidor, trocando o
 * fechamento (#totais-card-region); aqui só se copia de lá para os outros
 * dois, a cada troca.
 */
(() => {
  "use strict";

  const regiao = document.getElementById("totais-card-region");
  if (!regiao) return;

  const copiar = () => {
    const total = regiao.querySelector("[data-total-final]")?.textContent || "";
    const rotulo = regiao.querySelector("[data-rotulo-total]")?.dataset.rotuloTotal || "Total";
    document.querySelectorAll("[data-total-topo], [data-total-rodape]").forEach((el) => {
      el.textContent = total;
    });
    document.querySelectorAll("[data-rotulo-topo]").forEach((el) => {
      el.textContent = rotulo;
    });
    if (regiao.querySelector(".ct .v")) regiao.hidden = false;
  };

  new MutationObserver(copiar).observe(regiao, { childList: true, subtree: true });
})();
