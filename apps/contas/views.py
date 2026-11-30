from django.contrib.auth import login, logout
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from .forms import LoginForm


@never_cache
def entrar(request):
    if request.user.is_authenticated:
        return redirect("core:inicio")

    form = LoginForm(request.POST if request.method == "POST" else None, request=request)
    if request.method == "POST" and form.is_valid():
        login(request, form.usuario)  # renova a sessão (evita fixação de sessão)
        destino = request.POST.get("next") or request.GET.get("next") or ""
        if destino and url_has_allowed_host_and_scheme(
            destino, allowed_hosts={request.get_host()}, require_https=request.is_secure()
        ):
            return redirect(destino)
        return redirect("core:inicio")

    return render(request, "registration/login.html", {
        "form": form,
        "next": request.GET.get("next", ""),
    })


@require_POST
def sair(request):
    logout(request)  # invalida a sessão no servidor
    return redirect("contas:login")


def esqueci_senha(request):
    """Sem envio de e-mail no MVP: orienta a procurar o administrador."""
    return render(request, "registration/esqueci_senha.html")
