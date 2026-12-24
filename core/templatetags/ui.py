"""Peças pequenas dos templates: ícones de interface e a cor do status.

Os ícones são os traços do kit de redesenho (viewBox 20, só `path` e
`circle`), sempre decorativos: quem dá o nome é o texto ou o aria-label do
botão em volta.
"""

from django import template
from django.conf import settings
from django.utils.html import format_html
from django.utils.safestring import mark_safe

register = template.Library()

ICONES = {
    "voltar": '<path d="M16 10H4M9 5l-5 5 5 5"/>',
    "mais": '<path d="M10 4v12M4 10h12"/>',
    "buscar": '<circle cx="9" cy="9" r="5"/><path d="M13 13l4 4"/>',
    "abrir": '<path d="M6 8l4 4 4-4"/>',
    "desfazer": '<path d="M7 12L3 8l4-4M3 8h8.500a4 4 0 010 8H8"/>',
    "refazer": '<path d="M13 12l4-4-4-4M17 8H8.500a4 4 0 000 8H12"/>',
    "acoes": '<path stroke-width="2.6" d="M4 10h.01M10 10h.01M16 10h.01"/>',
    "ok": '<path d="M4 10.500l4 4 8-9"/>',
    "fechar": '<path d="M5 5l10 10M15 5L5 15"/>',
    "info": '<circle cx="10" cy="10" r="7"/><path d="M10 9.500v4M10 6.500h.01"/>',
    "anterior": '<path d="M12 5l-5 5 5 5"/>',
    "proxima": '<path d="M8 5l5 5-5 5"/>',
}

# Classe da cor de cada status (kit: r, e, a, n, c). "Em elaboração" usa a
# miniatura e a cor do rascunho.
STATUS_LETRA = {
    "rascunho": "r",
    "em_elaboracao": "r",
    "enviado": "e",
    "aprovado": "a",
    "rejeitado": "n",
    "cancelado": "c",
}


@register.simple_tag
def icone(nome):
    # O desenho é fixo deste módulo, sem dado do usuário.
    return format_html(
        '<svg class="i" viewBox="0 0 20 20" aria-hidden="true">{}</svg>', mark_safe(ICONES[nome])
    )


@register.filter
def status_letra(status):
    return STATUS_LETRA.get(status, "c")


@register.simple_tag
def miniatura(status):
    """A folha pequena na cor e no traço do status (lista do início)."""
    return format_html(
        '<svg class="mini m-{}" viewBox="0 0 40 54" aria-hidden="true">'
        '<rect x="1" y="1" width="38" height="52"/>'
        '<path d="M8 12h15M8 22h24M8 29h24M8 36h24M22 44h10"/></svg>',
        status_letra(status),
    )


def _duracao(segundos: int) -> str:
    if segundos % 3600 == 0:
        horas = segundos // 3600
        return f"{horas} hora{'s' if horas != 1 else ''}"
    minutos = max(segundos // 60, 1)
    return f"{minutos} minuto{'s' if minutos != 1 else ''}"


@register.simple_tag
def prazo_link_senha() -> str:
    """Quanto vale o link de nova senha, lido de PASSWORD_RESET_TIMEOUT."""
    return _duracao(int(settings.PASSWORD_RESET_TIMEOUT))
