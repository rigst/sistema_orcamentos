"""Saudação da página inicial: bom dia, boa tarde ou boa noite."""

from datetime import datetime

from django.utils import timezone


def saudacao(agora: datetime | None = None) -> str:
    hora = timezone.localtime(agora).hour if agora else timezone.localtime().hour
    if 5 <= hora < 12:
        return "Bom dia"
    if 12 <= hora < 18:
        return "Boa tarde"
    return "Boa noite"
