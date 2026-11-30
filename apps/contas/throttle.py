"""
Limitação temporária de tentativas repetidas de login (RNF01).

Usa o cache do Django (sem dependência extra). A chave combina o e-mail
informado e o IP de origem, para reduzir tentativas automatizadas sem permitir
que um terceiro bloqueie contas apenas conhecendo o e-mail.
"""
import hashlib

from django.conf import settings
from django.core.cache import cache


def _chave(request, email: str) -> str:
    ip = request.META.get("REMOTE_ADDR", "")
    bruto = f"{(email or '').strip().lower()}|{ip}"
    return "login:" + hashlib.sha256(bruto.encode()).hexdigest()


def bloqueado(request, email: str) -> bool:
    return cache.get(_chave(request, email), 0) >= settings.LOGIN_MAX_TENTATIVAS


def registrar_falha(request, email: str) -> None:
    chave = _chave(request, email)
    cache.add(chave, 0, settings.LOGIN_BLOQUEIO_SEGUNDOS)
    try:
        cache.incr(chave)
    except ValueError:  # chave expirou entre add e incr
        cache.set(chave, 1, settings.LOGIN_BLOQUEIO_SEGUNDOS)


def limpar(request, email: str) -> None:
    cache.delete(_chave(request, email))
