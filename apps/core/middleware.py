"""
Cabeçalhos de segurança adicionais (RNF02 — política de segurança de conteúdo).

Todos os scripts, estilos e fontes (Bootstrap) são servidos localmente, o que
permite uma CSP estrita, sem 'unsafe-inline' e sem CDN.
"""

CSP = "; ".join([
    "default-src 'self'",
    "script-src 'self'",
    "style-src 'self'",
    "img-src 'self' data:",
    "font-src 'self'",
    "connect-src 'self'",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
])


class SegurancaCabecalhosMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        resposta = self.get_response(request)
        # O painel /admin/ do Django usa estilos/scripts inline; mantém a CSP nas telas do MVP.
        if not request.path.startswith("/" + _admin_prefix()):
            resposta.headers.setdefault("Content-Security-Policy", CSP)
        resposta.headers.setdefault("Permissions-Policy", "geolocation=(), camera=(), microphone=()")
        if request.user.is_authenticated:
            # Páginas internas com dados pessoais não devem ficar em cache compartilhado.
            resposta.headers.setdefault("Cache-Control", "no-store, private")
        return resposta


def _admin_prefix() -> str:
    from django.conf import settings
    return settings.ADMIN_URL
