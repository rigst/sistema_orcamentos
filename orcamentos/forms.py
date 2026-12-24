from typing import cast

from django import forms
from django.core.exceptions import ValidationError
from django.utils.timezone import localdate

from catalogo.models import ItemCatalogo
from core.concurrency import OptimisticLockModelFormMixin
from core.form_fields import configurar_campo_mascarado, substituir_por_decimal_br
from core.formatting import formatar_cep_br, formatar_cpf_cnpj_br, formatar_telefone_br
from core.validators import validar_cep_basico, validar_cpf_cnpj_basico, validar_telefone_basico

from .models import ItemOrcamento, Orcamento

CAMPOS_EVENTO = (
    "evento_nome",
    "evento_periodo",
    "evento_local",
    "evento_estande",
    "evento_area",
    "evento_contato",
    "evento_telefone",
    "evento_email",
)
CAMPOS_CONTRATO = (
    "contrato_razao_social",
    "contrato_cnpj",
    "contrato_inscricao_estadual",
    "contrato_endereco",
    "contrato_cidade",
    "contrato_cep",
    "contrato_responsavel_nome",
    "contrato_responsavel_documento",
    "contrato_cargo_funcao",
    "contrato_telefone",
    "contrato_email",
)


# Título numa linha só: Enter e texto colado não podem gravar quebra de linha
# (o campo do editor é um textarea que cresce, mas o valor é sempre uma linha).
def titulo_em_uma_linha(valor) -> str:
    partes = (parte.strip() for parte in (valor or "").splitlines())
    return " ".join(parte for parte in partes if parte) or Orcamento.TITULO_GENERICO


CAMPOS_AJUSTE_GLOBAL = (
    "desconto_global_valor",
    "desconto_global_percentual",
    "acrescimo_global_valor",
    "acrescimo_global_percentual",
)


class OrcamentoForm(OptimisticLockModelFormMixin, forms.ModelForm):
    class Meta:
        model = Orcamento
        fields = [
            "numero",
            "cliente",
            "titulo",
            "descricao_inicial",
            "observacoes_gerais",
            "data_emissao",
            "validade_em",
            "evento_nome",
            "evento_periodo",
            "evento_local",
            "evento_estande",
            "evento_area",
            "evento_contato",
            "evento_telefone",
            "evento_email",
            "desconto_global_valor",
            "desconto_global_percentual",
            "acrescimo_global_valor",
            "acrescimo_global_percentual",
            "condicoes_pagamento",
            "valor_locacao",
            "valor_servico",
            "servicos_taxas_inclusos",
            "contrato_razao_social",
            "contrato_cnpj",
            "contrato_endereco",
            "contrato_cidade",
            "contrato_cep",
            "contrato_responsavel_nome",
            "contrato_responsavel_documento",
            "contrato_cargo_funcao",
            "contrato_telefone",
            "contrato_email",
            "contrato_inscricao_estadual",
        ]
        labels = {
            "titulo": "Título",
            "cliente": "Cliente",
            "descricao_inicial": "Descrição inicial",
            "observacoes_gerais": "Observações gerais",
            "data_emissao": "Data de emissão",
            "validade_em": "Validade",
            "condicoes_pagamento": "Condições de pagamento",
            "servicos_taxas_inclusos": "Serviços e taxas inclusos",
            "valor_locacao": "Valor de locação",
            "valor_servico": "Valor de serviço",
            "desconto_global_valor": "Desconto (R$)",
            "desconto_global_percentual": "Desconto (%)",
            "acrescimo_global_valor": "Acréscimo (R$)",
            "acrescimo_global_percentual": "Acréscimo (%)",
            "evento_nome": "Evento ou projeto",
            "evento_periodo": "Período",
            "evento_local": "Local",
            "evento_estande": "Estande",
            "evento_area": "Área",
            "evento_contato": "Contato",
            "evento_telefone": "Telefone do contato",
            "evento_email": "E-mail do contato",
            "contrato_razao_social": "Razão social",
            "contrato_cnpj": "CPF/CNPJ",
            "contrato_endereco": "Endereço",
            "contrato_cidade": "Cidade/UF",
            "contrato_cep": "CEP",
            "contrato_responsavel_nome": "Responsável",
            "contrato_responsavel_documento": "Documento do responsável",
            "contrato_cargo_funcao": "Cargo ou função",
            "contrato_inscricao_estadual": "Inscrição estadual",
            "contrato_telefone": "Telefone",
            "contrato_email": "E-mail",
        }
        widgets = {
            "titulo": forms.Textarea(
                attrs={"rows": 1, "data-titulo": "1", "form": "orcamento-main-form"}
            ),
            "data_emissao": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "validade_em": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)

        placeholders = {
            "numero": "Gerado automaticamente pelo sistema",
            "titulo": "Ex.: Orçamento de reforma da recepção",
            "descricao_inicial": "Resumo inicial do orçamento",
            "observacoes_gerais": "Observações internas ou gerais",
            "evento_nome": "Ex.: Expointer 2026",
            "evento_periodo": "Ex.: de 24/08 a 01/09/2026",
            "evento_local": "Ex.: Esteio - RS",
            "evento_estande": "Ex.: 562",
            "evento_area": "Ex.: 1.250m²",
            "evento_contato": "Nome dos contatos do projeto",
            "evento_email": "contato@cliente.com.br",
            "desconto_global_valor": "0.00",
            "desconto_global_percentual": "0.00",
            "acrescimo_global_valor": "0.00",
            "acrescimo_global_percentual": "0.00",
            "condicoes_pagamento": "Descreva as condições comerciais",
            "valor_locacao": "0.00",
            "valor_servico": "0.00",
            "servicos_taxas_inclusos": "Liste serviços e taxas inclusos",
            "contrato_razao_social": "Razão social para contrato",
            "contrato_cnpj": "00.000.000/0000-00",
            "contrato_endereco": "Endereço completo",
            "contrato_cidade": "Cidade",
            "contrato_cep": "00000-000",
            "contrato_responsavel_nome": "Responsável pela assinatura",
            "contrato_responsavel_documento": "RG e CPF do responsável",
            "contrato_cargo_funcao": "Cargo ou função",
            "contrato_telefone": "(00) 00000-0000",
            "contrato_email": "contrato@cliente.com.br",
            "contrato_inscricao_estadual": "Inscrição estadual",
        }

        for nome, field in self.fields.items():
            widget = field.widget
            if isinstance(
                widget,
                (
                    forms.TextInput,
                    forms.EmailInput,
                    forms.NumberInput,
                    forms.DateInput,
                    forms.Textarea,
                ),
            ):
                widget.attrs.setdefault("placeholder", placeholders.get(nome, ""))

        self.fields["numero"].required = False
        self.fields["data_emissao"].required = False
        # Nada disso trava mais a criação: sem título vale o genérico, sem
        # cliente o orçamento fica "a definir" até alguém escolher.
        self.fields["titulo"].required = False
        self.fields["cliente"].required = False
        cast(forms.ModelChoiceField, self.fields["cliente"]).empty_label = Orcamento.SEM_CLIENTE
        self.fields["numero"].widget.attrs.update(
            {
                "readonly": "readonly",
                "tabindex": "-1",
            }
        )

        for nome_campo in [
            "desconto_global_valor",
            "desconto_global_percentual",
            "acrescimo_global_valor",
            "acrescimo_global_percentual",
            "valor_locacao",
            "valor_servico",
        ]:
            self.fields[nome_campo].required = False
            substituir_por_decimal_br(self, nome_campo, currency=nome_campo.endswith("_valor"))

        configurar_campo_mascarado(self, "evento_telefone", "phone", placeholder="(00) 00000-0000")
        configurar_campo_mascarado(
            self, "contrato_cnpj", "cpf_cnpj", placeholder="00.000.000/0000-00"
        )
        configurar_campo_mascarado(
            self, "contrato_telefone", "phone", placeholder="(00) 00000-0000"
        )
        configurar_campo_mascarado(self, "contrato_cep", "cep", placeholder="00000-000")
        for nome in [
            "descricao_inicial",
            "observacoes_gerais",
            "condicoes_pagamento",
            "servicos_taxas_inclusos",
        ]:
            self.fields[nome].widget.attrs["rows"] = 3
        if not self.instance.pk and not self.is_bound:
            self.fields["data_emissao"].initial = localdate()
        self._configuracao = self._configuracao_da_empresa(user)
        if user is not None:
            from clientes.models import Cliente
            from core.tenancy import queryset_da_empresa

            cast(forms.ModelChoiceField, self.fields["cliente"]).queryset = queryset_da_empresa(
                Cliente.objects.filter(ativo=True).order_by("nome_razao_social"), user
            )
        if not self.instance.pk and not self.is_bound and self._configuracao is not None:
            data_inicial = self.fields["data_emissao"].initial or localdate()
            validade = self._configuracao.validade_a_partir(data_inicial)
            if validade and not self.initial.get("validade_em"):
                self.initial["validade_em"] = validade
                self.fields["validade_em"].initial = validade
        # Ajustes globais ficam ao lado dos totais, fora do <form> principal na
        # página: o atributo `form` os amarra a ele mesmo assim.
        for nome in (*CAMPOS_AJUSTE_GLOBAL, "cliente"):
            self.fields[nome].widget.attrs["form"] = "orcamento-main-form"

    def _configuracao_da_empresa(self, user):
        """O cadastro único da empresa (não há mais escolha no orçamento)."""
        if self.instance.pk and self.instance.configuracao_empresa_id:
            return self.instance.configuracao_empresa
        if user is None:
            return None
        from core.tenancy import obter_grupo_empresa_usuario
        from relatorios.models import ConfiguracaoEmpresa

        return ConfiguracaoEmpresa.da_empresa(obter_grupo_empresa_usuario(user))

    def clean_evento_telefone(self):
        valor = (self.cleaned_data.get("evento_telefone") or "").strip()
        if not valor:
            return ""
        validar_telefone_basico(valor, campo="Telefone do evento")
        return formatar_telefone_br(valor)

    def clean_titulo(self):
        return titulo_em_uma_linha(self.cleaned_data.get("titulo"))

    def clean(self):
        cleaned_data = super().clean()
        configuracao = self._configuracao
        validade_em = cleaned_data.get("validade_em")
        data_emissao = cleaned_data.get("data_emissao") or localdate()
        cleaned_data["data_emissao"] = data_emissao
        if configuracao and not validade_em:
            validade_calculada = configuracao.validade_a_partir(data_emissao)
            if validade_calculada:
                cleaned_data["validade_em"] = validade_calculada
        return cleaned_data

    def clean_contrato_cnpj(self):
        valor = (self.cleaned_data.get("contrato_cnpj") or "").strip()
        if not valor:
            return ""
        validar_cpf_cnpj_basico(valor)
        return formatar_cpf_cnpj_br(valor)

    def clean_contrato_telefone(self):
        valor = (self.cleaned_data.get("contrato_telefone") or "").strip()
        if not valor:
            return ""
        validar_telefone_basico(valor, campo="Telefone contratual")
        return formatar_telefone_br(valor)

    def clean_contrato_cep(self):
        valor = (self.cleaned_data.get("contrato_cep") or "").strip()
        if not valor:
            return ""
        validar_cep_basico(valor)
        return formatar_cep_br(valor)


class OrcamentoRapidoForm(forms.Form):
    """Criação sem travas: os dois campos são opcionais."""

    titulo = forms.CharField(
        required=False,
        max_length=255,
        label="Título",
        widget=forms.TextInput(attrs={"placeholder": Orcamento.TITULO_GENERICO}),
    )
    cliente: forms.ModelChoiceField = forms.ModelChoiceField(
        queryset=None,
        required=False,
        label="Cliente",
        empty_label=Orcamento.SEM_CLIENTE,
    )

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        from clientes.models import Cliente
        from core.tenancy import queryset_da_empresa

        clientes = Cliente.objects.filter(ativo=True).order_by("nome_razao_social")
        clientes = queryset_da_empresa(clientes, user) if user is not None else clientes.none()
        cast(forms.ModelChoiceField, self.fields["cliente"]).queryset = clientes

    def clean_titulo(self):
        return titulo_em_uma_linha(self.cleaned_data.get("titulo"))


class ItemOrcamentoForm(OptimisticLockModelFormMixin, forms.ModelForm):
    class Meta:
        model = ItemOrcamento
        fields = [
            "item_catalogo",
            "ordem",
            "codigo_item",
            "nome",
            "descricao",
            "unidade_medida",
            "quantidade",
            "valor_unitario",
            "desconto_valor",
            "desconto_percentual",
            "acrescimo_valor",
            "acrescimo_percentual",
            "observacoes",
        ]
        widgets = {
            "descricao": forms.Textarea(),
            "observacoes": forms.Textarea(),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        queryset = (
            ItemCatalogo.objects.filter(ativo=True).select_related("categoria").order_by("nome")
        )
        if user is not None:
            from core.tenancy import queryset_da_empresa

            queryset = queryset_da_empresa(queryset, user)
        cast(forms.ModelChoiceField, self.fields["item_catalogo"]).queryset = queryset
        self.fields["item_catalogo"].required = False
        self.fields["nome"].required = False
        self.fields["unidade_medida"].required = False
        self.fields["ordem"].required = False
        for nome_campo in [
            "quantidade",
            "valor_unitario",
            "desconto_valor",
            "desconto_percentual",
            "acrescimo_valor",
            "acrescimo_percentual",
        ]:
            if nome_campo != "quantidade" and nome_campo != "valor_unitario":
                self.fields[nome_campo].required = False
            substituir_por_decimal_br(
                self,
                nome_campo,
                currency=nome_campo.endswith("_valor") or nome_campo == "valor_unitario",
            )
        self.fields["valor_unitario"].required = False

        self.fields["codigo_item"].required = False
        self.fields["codigo_item"].widget.attrs.update(
            {
                "readonly": "readonly",
                "tabindex": "-1",
                "placeholder": "Gerado automaticamente pelo sistema",
            }
        )
        self.fields["ordem"].widget = forms.HiddenInput()
        self.fields["codigo_item"].widget = forms.HiddenInput()
        self.fields["nome"].widget = forms.HiddenInput()
        self.fields["unidade_medida"].widget = forms.HiddenInput()
        self.fields["descricao"].widget.attrs["rows"] = 2
        self.fields["observacoes"].widget = forms.HiddenInput()

    def aplicar_defaults_catalogo(self, cleaned_data):
        item_catalogo = cleaned_data.get("item_catalogo")

        if item_catalogo:
            if not cleaned_data.get("nome"):
                cleaned_data["nome"] = item_catalogo.nome
            if not cleaned_data.get("descricao"):
                cleaned_data["descricao"] = item_catalogo.descricao_padrao
            if not cleaned_data.get("unidade_medida"):
                cleaned_data["unidade_medida"] = item_catalogo.unidade_medida

            valor_unitario = cleaned_data.get("valor_unitario")
            if valor_unitario is None:
                cleaned_data["valor_unitario"] = item_catalogo.valor_unitario_padrao

        return cleaned_data

    def clean(self):
        cleaned_data = super().clean()
        cleaned_data = self.aplicar_defaults_catalogo(cleaned_data)

        if not cleaned_data.get("item_catalogo") and not cleaned_data.get("nome"):
            self.add_error("item_catalogo", "Este campo é obrigatório.")

        if not cleaned_data.get("unidade_medida"):
            self.add_error("unidade_medida", "Este campo é obrigatório.")
        if cleaned_data.get("valor_unitario") is None:
            self.add_error("valor_unitario", "Este campo é obrigatório.")

        return cleaned_data

    def construir_item_preview(self, orcamento):
        cleaned_data = self.aplicar_defaults_catalogo(dict(self.cleaned_data))
        item = ItemOrcamento(
            orcamento=orcamento,
            item_catalogo=cleaned_data.get("item_catalogo"),
            ordem=cleaned_data.get("ordem") or 1,
            codigo_item=cleaned_data.get("codigo_item") or "",
            nome=cleaned_data.get("nome") or "Prévia",
            descricao=cleaned_data.get("descricao") or "",
            unidade_medida=cleaned_data.get("unidade_medida") or "un",
            quantidade=cleaned_data.get("quantidade") or 1,
            valor_unitario=cleaned_data.get("valor_unitario") or 0,
            desconto_valor=cleaned_data.get("desconto_valor") or 0,
            desconto_percentual=cleaned_data.get("desconto_percentual") or 0,
            acrescimo_valor=cleaned_data.get("acrescimo_valor") or 0,
            acrescimo_percentual=cleaned_data.get("acrescimo_percentual") or 0,
            observacoes=cleaned_data.get("observacoes") or "",
        )

        erro_validacao = None
        try:
            item.clean()
        except ValidationError as exc:
            if hasattr(exc, "messages"):
                erro_validacao = " ".join(exc.messages)
            else:
                erro_validacao = str(exc)

        item.subtotal = item.calcular_subtotal()
        item.divergencias_catalogo = item.campos_divergentes_catalogo()
        return item, erro_validacao
