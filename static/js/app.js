/*
 * Comportamentos de todas as telas. Antes viviam num <script> inline do
 * base.html; aqui ficam sob a CSP sem precisar de nonce.
 *
 * - números e máscaras (decimal BR, CPF/CNPJ, telefone, CEP, maiúsculas);
 * - aviso de alteração não salva e rascunho local (localStorage) dos
 *   formulários marcados com data-draft-key;
 * - confirmação (data-confirm) e envio automático dos filtros (data-autosubmit);
 * - menu do celular, avisos (toast) e a janela que abre formulários de outra
 *   página (data-open-panel-modal), usada no catálogo.
 */
(() => {
  "use strict";

  const PREFIXO_RASCUNHO = "codex-draft:";
  const CHAVE_CONTEXTO = "codex-draft-context-v1";

  // ------------------------------------------------------------ rascunho local

  const contextoAtual = () => {
    const corpo = document.body.dataset;
    return {
      authenticated: corpo.usuario !== undefined && corpo.usuario !== "",
      userId: corpo.usuario || "",
      companyId: corpo.empresa || "",
    };
  };

  // Outro usuário ou outra empresa no mesmo navegador: apaga os rascunhos.
  const sincronizarContexto = () => {
    try {
      const atual = JSON.stringify(contextoAtual());
      const anterior = localStorage.getItem(CHAVE_CONTEXTO);
      if (anterior && anterior !== atual) {
        for (let i = localStorage.length - 1; i >= 0; i -= 1) {
          const chave = localStorage.key(i);
          if (chave && chave.startsWith(PREFIXO_RASCUNHO)) localStorage.removeItem(chave);
        }
      }
      localStorage.setItem(CHAVE_CONTEXTO, atual);
    } catch (erro) {
      // sem localStorage o app segue funcionando
    }
  };

  // ------------------------------------------------------------ números e máscaras

  const normalizarDecimal = (valor) => {
    const bruto = String(valor || "").replaceAll(/[^\d,.-]/g, "").trim();
    if (!bruto) return "";
    const sinal = bruto.startsWith("-") ? "-" : "";
    const limpo = bruto.replaceAll("-", "");
    const separador = Math.max(limpo.lastIndexOf(","), limpo.lastIndexOf("."));
    if (separador === -1) return sinal + limpo.replaceAll(/[.,]/g, "");
    const inteiro = limpo.slice(0, separador).replaceAll(/[.,]/g, "");
    const decimal = limpo.slice(separador + 1).replaceAll(/[.,]/g, "");
    return `${sinal}${inteiro || "0"},${decimal}`;
  };

  const formatar = (valor, casas, moeda) => {
    const normalizado = normalizarDecimal(valor);
    if (!normalizado) return "";
    const numero = Number(normalizado.replaceAll(".", "").replace(",", "."));
    if (!Number.isFinite(numero)) return valor;
    const opcoes = { minimumFractionDigits: casas, maximumFractionDigits: casas };
    if (moeda) Object.assign(opcoes, { style: "currency", currency: "BRL" });
    return new Intl.NumberFormat("pt-BR", opcoes).format(numero);
  };

  const ligarDecimal = (campo) => {
    if (campo.dataset.brBound === "1") return;
    campo.dataset.brBound = "1";
    const moeda = campo.dataset.brCurrency === "1";
    const casas = Number.parseInt(campo.dataset.decimalPlaces || "2", 10);
    const exibir = () => {
      if (!campo.value && campo.dataset.zeroCleared === "1") {
        campo.value = formatar("0", casas, moeda);
      } else if (campo.value) {
        campo.value = formatar(campo.value, casas, moeda);
      }
      campo.dataset.zeroCleared = "0";
    };
    const editar = () => {
      if (!campo.value) return;
      const normalizado = normalizarDecimal(campo.value);
      const zero = normalizado === `0,${"0".repeat(casas)}`;
      campo.value = zero ? "" : normalizado;
      campo.dataset.zeroCleared = zero ? "1" : "0";
    };
    campo.addEventListener("focus", editar);
    campo.addEventListener("blur", exibir);
    exibir();
  };

  const so = (valor, limite) => String(valor || "").replaceAll(/\D/g, "").slice(0, limite);

  const MASCARAS = {
    cpf_cnpj: (valor) => {
      const d = so(valor, 14);
      if (d.length <= 11) {
        return d
          .replace(/^(\d{3})(\d)/, "$1.$2")
          .replace(/^(\d{3})\.(\d{3})(\d)/, "$1.$2.$3")
          .replace(/\.(\d{3})(\d{1,2})$/, ".$1-$2");
      }
      return d
        .replace(/^(\d{2})(\d)/, "$1.$2")
        .replace(/^(\d{2})\.(\d{3})(\d)/, "$1.$2.$3")
        .replace(/\.(\d{3})(\d)/, ".$1/$2")
        .replace(/(\d{4})(\d{1,2})$/, "$1-$2");
    },
    phone: (valor) => {
      const d = so(valor, 11);
      if (d.length <= 2) return d;
      if (d.length <= 6) return `(${d.slice(0, 2)}) ${d.slice(2)}`;
      const meio = d.length <= 10 ? 6 : 7;
      return `(${d.slice(0, 2)}) ${d.slice(2, meio)}-${d.slice(meio)}`;
    },
    cep: (valor) => {
      const d = so(valor, 8);
      return d.length <= 5 ? d : `${d.slice(0, 5)}-${d.slice(5)}`;
    },
  };

  const ligarMascara = (campo) => {
    if (campo.dataset.brMaskBound === "1") return;
    campo.dataset.brMaskBound = "1";
    const mascara = MASCARAS[campo.dataset.brMask];
    if (!mascara) return;
    const aplicar = () => {
      campo.value = mascara(campo.value);
    };
    campo.addEventListener("input", aplicar);
    campo.addEventListener("blur", aplicar);
    aplicar();
  };

  const ligarMaiusculas = (campo) => {
    if (campo.dataset.upperBound === "1") return;
    campo.dataset.upperBound = "1";
    const aplicar = () => {
      campo.value = String(campo.value || "").toUpperCase();
    };
    campo.addEventListener("input", aplicar);
    campo.addEventListener("blur", aplicar);
    aplicar();
  };

  // ------------------------------------------------------------ alteração não salva

  const serializar = (form) => {
    const pares = [];
    for (const [chave, valor] of new FormData(form).entries()) {
      const texto = valor instanceof File ? `file:${valor.name}:${valor.size}` : String(valor);
      pares.push([chave, texto]);
    }
    pares.sort((a, b) => a[0].localeCompare(b[0]) || a[1].localeCompare(b[1]));
    return JSON.stringify(pares);
  };

  const ligarAvisoNaoSalvo = (form) => {
    if (form.dataset.unsavedBound === "1") return;
    form.dataset.unsavedBound = "1";
    const fotografar = () => {
      form.dataset.initialState = serializar(form);
      form.dataset.isDirty = "0";
    };
    const avaliar = () => {
      form.dataset.isDirty = serializar(form) === form.dataset.initialState ? "0" : "1";
    };
    form.addEventListener("input", avaliar);
    form.addEventListener("change", avaliar);
    form.addEventListener("submit", () => {
      form.dataset.isSubmitting = "1";
    });
    form.addEventListener("codex:mark-clean", fotografar);
    fotografar();
  };

  const capturarCampos = (form) => {
    const dados = {};
    form.querySelectorAll("input, select, textarea").forEach((campo) => {
      if (!campo.name || ["password", "hidden", "file"].includes(campo.type) || campo.disabled) return;
      if (campo.type === "checkbox") dados[campo.name] = campo.checked;
      else if (campo.type !== "radio") dados[campo.name] = campo.value;
      else if (campo.checked) dados[campo.name] = campo.value;
    });
    return dados;
  };

  const restaurarCampos = (form, dados) => {
    Object.entries(dados).forEach(([nome, valor]) => {
      const seletor = `[name="${CSS.escape(nome)}"]`;
      const campo = form.querySelector(seletor);
      if (!campo) return;
      if (campo.type === "checkbox") {
        campo.checked = Boolean(valor);
      } else if (campo.type === "radio") {
        const escolhido = form.querySelector(`${seletor}[value="${CSS.escape(String(valor))}"]`);
        if (escolhido) escolhido.checked = true;
      } else {
        campo.value = valor;
      }
    });
  };

  const ligarRascunho = (form) => {
    if (form.dataset.draftBound === "1" || !form.dataset.draftKey) return;
    form.dataset.draftBound = "1";
    const chave = `${PREFIXO_RASCUNHO}${form.dataset.draftKey}`;
    const alvo = form.dataset.draftStatusTarget ? document.querySelector(form.dataset.draftStatusTarget) : null;
    const avisar = (texto) => {
      if (alvo) alvo.textContent = texto;
    };
    let espera = null;
    const gravar = () => {
      try {
        localStorage.setItem(chave, JSON.stringify(capturarCampos(form)));
        avisar("Rascunho salvo neste navegador.");
      } catch (erro) {
        // sem localStorage não há rascunho, e o formulário segue normal
      }
    };
    try {
      const bruto = localStorage.getItem(chave);
      if (bruto) {
        restaurarCampos(form, JSON.parse(bruto));
        avisar("Rascunho restaurado automaticamente.");
        form.dispatchEvent(new Event("change", { bubbles: true }));
      }
    } catch (erro) {
      localStorage.removeItem(chave);
    }
    const agendar = () => {
      clearTimeout(espera);
      espera = setTimeout(gravar, 350);
    };
    form.addEventListener("input", agendar);
    form.addEventListener("change", agendar);
    form.addEventListener("submit", () => {
      form.dataset.isSubmitting = "1";
    });
    form.addEventListener("codex:mark-clean", () => {
      if (form.dataset.clearDraftOnSubmit === "1") {
        localStorage.removeItem(chave);
        if (form.dataset.keepDraftMessage !== "1") avisar("");
      } else {
        gravar();
      }
      form.dataset.isSubmitting = "0";
    });
  };

  // ------------------------------------------------------------ confirmação e filtros

  const ligarConfirmacao = (form) => {
    if (form.dataset.confirmBound === "1") return;
    form.dataset.confirmBound = "1";
    form.addEventListener("submit", (evento) => {
      const pergunta = form.dataset.confirm || "";
      if (pergunta && !window.confirm(pergunta)) evento.preventDefault();
    });
  };

  // Filtro que muda de opção envia sozinho; o campo de busca vai pelo Enter.
  const ligarAutoEnvio = (form) => {
    if (form.dataset.autoBound === "1") return;
    form.dataset.autoBound = "1";
    form.addEventListener("change", (evento) => {
      if (evento.target.matches("select")) form.requestSubmit();
    });
  };

  const iniciar = (escopo = document) => {
    escopo.querySelectorAll("input[data-br-decimal='1']").forEach(ligarDecimal);
    escopo.querySelectorAll("input[data-br-mask]").forEach(ligarMascara);
    escopo.querySelectorAll("input[data-force-uppercase='1']").forEach(ligarMaiusculas);
    escopo.querySelectorAll("form[data-unsaved-warning='1']").forEach(ligarAvisoNaoSalvo);
    escopo.querySelectorAll("form[data-draft-key]").forEach(ligarRascunho);
    escopo.querySelectorAll("form[data-confirm]").forEach(ligarConfirmacao);
    escopo.querySelectorAll("form[data-autosubmit]").forEach(ligarAutoEnvio);
  };

  // ------------------------------------------------------------ avisos (toast)

  const regiaoDeAvisos = () => {
    let regiao = document.querySelector(".toasts");
    if (!regiao) {
      regiao = document.createElement("div");
      regiao.className = "toasts";
      document.body.append(regiao);
    }
    return regiao;
  };

  const BOTAO_DISPENSAR =
    '<button type="button" class="k" aria-label="Dispensar aviso" data-dispensar>' +
    '<svg class="i" viewBox="0 0 20 20" aria-hidden="true"><path d="M5 5l10 10M15 5L5 15"/></svg></button>';

  // Texto sempre por textContent: o aviso pode trazer nome digitado pelo usuário.
  const avisar = (texto, tipo = "status") => {
    const aviso = document.createElement("div");
    aviso.className = "toast";
    aviso.setAttribute("role", tipo === "erro" ? "alert" : "status");
    const corpo = document.createElement("span");
    corpo.textContent = texto;
    aviso.append(corpo);
    aviso.insertAdjacentHTML("beforeend", BOTAO_DISPENSAR);
    regiaoDeAvisos().append(aviso);
  };

  document.addEventListener("click", (evento) => {
    const botao = evento.target.closest("[data-dispensar]");
    if (botao) botao.closest(".toast")?.remove();
  });

  // Erro de validação vindo do servidor: um aviso só, no topo da pilha.
  const avisarErroDeFormulario = () => {
    if (!document.querySelector("form[method='post'] .er, form[method='post'] [aria-invalid='true']")) return;
    if (document.querySelector("[data-erro-geral]")) return;
    avisar("Não foi possível salvar. Revise os campos destacados.", "erro");
    document.querySelector(".toast:last-child")?.setAttribute("data-erro-geral", "1");
  };

  // ------------------------------------------------------------ menu do celular

  const ligarMenuDoCelular = () => {
    const botao = document.querySelector(".burger");
    if (!botao) return;
    const fechar = () => {
      document.body.classList.remove("aberto");
      botao.setAttribute("aria-expanded", "false");
      botao.textContent = "Menu";
    };
    botao.addEventListener("click", () => {
      const abrir = !document.body.classList.contains("aberto");
      document.body.classList.toggle("aberto", abrir);
      botao.setAttribute("aria-expanded", String(abrir));
      botao.textContent = abrir ? "Fechar" : "Menu";
    });
    document.addEventListener("keydown", (evento) => {
      if (evento.key === "Escape" && document.body.classList.contains("aberto")) {
        fechar();
        botao.focus();
      }
    });
  };

  // ------------------------------------------------------------ janela de outra página

  const ligarJanela = () => {
    const veu = document.getElementById("panel-modal");
    if (!veu) return;
    const conteudo = veu.querySelector("[data-janela-conteudo]");
    const titulo = veu.querySelector("[data-janela-titulo]");
    let origem = null;

    const fechar = () => {
      veu.hidden = true;
      conteudo.replaceChildren();
      document.body.classList.remove("modal-open");
      origem?.focus();
    };

    const extrair = (html) => {
      const doc = new DOMParser().parseFromString(html, "text/html");
      return { form: doc.querySelector("[data-janela]"), h1: doc.querySelector("main h1") };
    };

    const mostrar = (html, url) => {
      const { form, h1 } = extrair(html);
      if (!form) {
        window.location.href = url;
        return;
      }
      titulo.textContent = h1 ? h1.textContent.trim() : "";
      conteudo.replaceChildren(document.importNode(form, true));
      conteudo.dataset.actionUrl = url;
      iniciar(conteudo);
      conteudo.querySelector("input:not([type=hidden]), select, textarea")?.focus();
    };

    const abrir = async (url) => {
      veu.hidden = false;
      document.body.classList.add("modal-open");
      conteudo.innerHTML = '<p class="carregando">Carregando…</p>';
      try {
        const resposta = await fetch(url, { headers: { "X-Requested-With": "XMLHttpRequest" } });
        if (!resposta.ok) throw new Error(String(resposta.status));
        mostrar(await resposta.text(), url);
      } catch (erro) {
        window.location.href = url;
      }
    };

    document.addEventListener("click", (evento) => {
      if (evento.target.closest("[data-close-panel-modal]") || evento.target === veu) {
        fechar();
        return;
      }
      const gatilho = evento.target.closest("[data-open-panel-modal='1']");
      if (!gatilho) return;
      evento.preventDefault();
      origem = gatilho;
      void abrir(gatilho.dataset.panelUrl || gatilho.getAttribute("href"));
    });

    document.addEventListener("keydown", (evento) => {
      if (evento.key === "Escape" && !veu.hidden) fechar();
    });

    veu.addEventListener("submit", async (evento) => {
      const form = evento.target;
      if (!(form instanceof HTMLFormElement)) return;
      evento.preventDefault();
      form.dataset.isSubmitting = "1";
      const url = form.getAttribute("action") || conteudo.dataset.actionUrl;
      try {
        const resposta = await fetch(url, {
          method: "POST",
          headers: { "X-Requested-With": "XMLHttpRequest" },
          body: new FormData(form),
        });
        // Sucesso: o Django redireciona para a lista.
        if (resposta.redirected) {
          window.location.reload();
          return;
        }
        mostrar(await resposta.text(), url);
      } catch (erro) {
        window.location.reload();
      }
    });
  };

  // ------------------------------------------------------------ arquivo escolhido

  document.addEventListener("change", (evento) => {
    const campo = evento.target;
    if (!(campo instanceof HTMLInputElement) || campo.type !== "file") return;
    const caixa = campo.closest(".up");
    const nome = caixa?.querySelector("[data-arquivo-nome]");
    if (!nome || !campo.files.length) return;
    nome.textContent = campo.files[0].name;
    const botao = caixa.querySelector("[data-arquivo-botao]");
    if (botao) botao.textContent = "Trocar arquivo";
  });

  // ------------------------------------------------------------ envio de formulário

  document.addEventListener("submit", (evento) => {
    const form = evento.target;
    if (!(form instanceof HTMLFormElement)) return;
    form.querySelectorAll("input[data-br-decimal='1']").forEach((campo) => {
      campo.value = normalizarDecimal(campo.value);
    });
  });

  window.addEventListener("beforeunload", (evento) => {
    const sujo = Array.from(document.querySelectorAll("form[data-unsaved-warning='1']")).find(
      (form) => form.dataset.isDirty === "1" && form.dataset.isSubmitting !== "1"
    );
    if (sujo) evento.preventDefault();
  });

  document.addEventListener("codex:refresh-decimals", (evento) => {
    iniciar(evento.detail?.scope || document);
  });

  window.Orcamentos = Object.assign(window.Orcamentos || {}, { avisar, iniciar, normalizarDecimal });

  sincronizarContexto();
  iniciar();
  avisarErroDeFormulario();
  ligarMenuDoCelular();
  ligarJanela();
})();
