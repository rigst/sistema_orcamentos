/*
 * Título do orçamento no editor: um textarea que cresce com o texto, mas que
 * nunca grava quebra de linha. Enter não quebra (salva, como sair do campo);
 * texto colado com quebras vira uma linha só. A troca usa insertText, que
 * entra no histórico do próprio campo: Ctrl+Z dentro dele continua
 * desfazendo a colagem. O formulário também limpa as quebras no servidor.
 */
(() => {
  "use strict";

  const QUEBRAS = /\s*[\r\n]+\s*/g;

  const crescer = (campo) => {
    if (CSS.supports("field-sizing", "content")) return;
    campo.style.height = "auto";
    campo.style.height = `${campo.scrollHeight}px`;
  };

  document.querySelectorAll("textarea[data-titulo]").forEach((campo) => {
    campo.addEventListener("beforeinput", (evento) => {
      if (evento.inputType === "insertLineBreak" || evento.inputType === "insertParagraph") {
        evento.preventDefault();
        campo.dispatchEvent(new Event("change", { bubbles: true }));
      }
    });
    campo.addEventListener("paste", (evento) => {
      const colado = evento.clipboardData?.getData("text") || "";
      if (!/[\r\n]/.test(colado)) return;
      evento.preventDefault();
      const limpo = colado.replace(QUEBRAS, " ").trim();
      if (!document.execCommand("insertText", false, limpo)) campo.setRangeText(limpo, campo.selectionStart, campo.selectionEnd, "end");
      campo.dispatchEvent(new Event("input", { bubbles: true }));
    });
    campo.addEventListener("input", () => {
      if (/[\r\n]/.test(campo.value)) campo.value = campo.value.replace(QUEBRAS, " ");
      crescer(campo);
    });
    crescer(campo);
  });
})();
