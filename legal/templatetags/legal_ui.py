"""Índice da página de documento legal.

O texto vem do banco, sanitizado e com o hash gravado no aceite; aqui só se
põe um `id` em cada `<h2>` na hora de mostrar, para o índice lateral apontar
para eles. O texto em si não muda.
"""

import re

from django import template
from django.utils.html import strip_tags
from django.utils.safestring import mark_safe

register = template.Library()

TITULO = re.compile(r"<h2>(.*?)</h2>", re.DOTALL)


@register.filter
def indice_legal(corpo) -> list[tuple[str, str]]:
    """[(âncora, título)] de cada seção do documento."""
    return [(f"s{n}", strip_tags(t).strip()) for n, t in enumerate(TITULO.findall(str(corpo)), 1)]


@register.filter
def com_ancoras(corpo):
    contador = iter(range(1, 10_000))
    # O corpo já é HTML sanitizado (Documento.corpo_seguro); só entra o id.
    return mark_safe(
        TITULO.sub(lambda m: f'<h2 id="s{next(contador)}">{m.group(1)}</h2>', str(corpo))
    )
