from django.contrib.auth.decorators import login_required
from django.shortcuts import render


@login_required
def inicio(request):
    """Tela 1 — menu principal."""
    return render(request, "core/inicio.html")


# Páginas de erro genéricas: nunca expõem caminhos, consultas ou credenciais.
def erro_403(request, exception=None):
    return render(request, "core/erro.html", {"codigo": 403, "titulo": "Acesso não permitido",
        "mensagem": "Você não tem permissão para acessar esta página."}, status=403)


def erro_404(request, exception=None):
    return render(request, "core/erro.html", {"codigo": 404, "titulo": "Página não encontrada",
        "mensagem": "O endereço acessado não existe ou foi removido."}, status=404)


def erro_500(request):
    return render(request, "core/erro.html", {"codigo": 500, "titulo": "Não foi possível concluir a operação",
        "mensagem": "Não foi possível concluir a operação. Tente novamente."}, status=500)
