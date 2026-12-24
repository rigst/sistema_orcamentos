"""Leitura de templates para os testes que varrem a anatomia das telas."""

import re
from pathlib import Path

from django.conf import settings

TEMPLATES = Path(settings.BASE_DIR) / "templates"


def com_includes(texto: str, nivel: int = 3) -> str:
    """O template com os parciais que ele inclui, e os que esses incluem."""
    if nivel == 0:
        return texto
    incluidos = re.findall(r'{% include "([^"]+)"', texto)
    return texto + "".join(
        com_includes((TEMPLATES / nome).read_text(), nivel - 1) for nome in incluidos
    )
