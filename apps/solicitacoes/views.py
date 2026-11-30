"""Camada Controller — recebe as ações da interface e aciona as regras (services)."""
import logging

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.core.exceptions import PermissionDenied
from django.db import DatabaseError
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from . import services
from .forms import MSG_ERRO_GERAL, AtualizarSolicitacaoForm, FiltroForm, SolicitacaoForm
from .models import Categoria, Solicitacao

logger = logging.getLogger(__name__)

MSG_FALHA = "Não foi possível concluir a operação. Tente novamente."


@login_required
@require_http_methods(["GET", "POST"])
def nova(request):
    form = SolicitacaoForm(request.POST if request.method == "POST" else None)
    if request.method == "POST":
        if form.is_valid():
            try:
                services.registrar_solicitacao(usuario=request.user, **form.cleaned_data)
            except DatabaseError:
                logger.exception("Falha ao registrar solicitação")
                messages.error(request, MSG_FALHA)
            else:
                messages.success(request, "Solicitação cadastrada com sucesso!")
                return redirect("solicitacoes:lista")
        else:
            messages.error(request, MSG_ERRO_GERAL)
    return render(request, "solicitacoes/nova.html", {"form": form})


@login_required
def lista(request):
    filtro = FiltroForm(request.GET or None)
    qs = Solicitacao.objects.select_related("categoria", "usuario_responsavel")

    if filtro.is_valid():
        d = filtro.cleaned_data
        if d.get("q"):
            qs = qs.filter(Q(descricao__icontains=d["q"]) | Q(nome_solicitante__icontains=d["q"]))
        if d.get("categoria"):
            qs = qs.filter(categoria=d["categoria"])
        if d.get("status"):
            qs = qs.filter(status=d["status"])

    # Indicadores gerais (RF-08): refletem todos os registros existentes.
    contagem = {
        item["status"]: item["total"]
        for item in Solicitacao.objects.values("status").annotate(total=Count("id"))
    }
    S = Solicitacao.Status
    indicadores = {
        "total": sum(contagem.values()),
        "abertas": contagem.get(S.ABERTA, 0),
        "andamento": contagem.get(S.EM_ANDAMENTO, 0),
        "aguardando": contagem.get(S.AGUARDANDO, 0),
        "concluidas": contagem.get(S.CONCLUIDA, 0),
    }

    paginador = Paginator(qs, settings.SOLICITACOES_POR_PAGINA)
    pagina = paginador.get_page(request.GET.get("pagina"))
    faixa = list(paginador.get_elided_page_range(pagina.number, on_each_side=1, on_ends=1))
    params = request.GET.copy()
    params.pop("pagina", None)

    return render(request, "solicitacoes/lista.html", {
        "pagina": pagina,
        "faixa": faixa,
        "reticencias": Paginator.ELLIPSIS,
        "indicadores": indicadores,
        "categorias": Categoria.objects.all(),
        "status_opcoes": Solicitacao.Status.choices,
        "filtro_q": request.GET.get("q", "")[:100],
        "filtro_categoria": request.GET.get("categoria", ""),
        "filtro_status": request.GET.get("status", ""),
        "querystring": params.urlencode(),
    })


@login_required
def detalhe(request, pk):
    solicitacao = get_object_or_404(
        Solicitacao.objects.select_related("categoria", "usuario_responsavel", "usuario_registro"), pk=pk
    )
    historico = solicitacao.historico.select_related("usuario")
    return render(request, "solicitacoes/detalhe.html", {
        "s": solicitacao, "historico": historico,
    })


@login_required
@require_http_methods(["GET", "POST"])
def atualizar(request, pk):
    if not request.user.is_active or request.user.perfil != request.user.Perfil.ADMINISTRADOR:
        raise PermissionDenied
        
    solicitacao = get_object_or_404(
        Solicitacao.objects.select_related("categoria", "usuario_responsavel"), pk=pk
    )
    inicial = {
        "status": solicitacao.status,
        "prioridade": solicitacao.prioridade,
        "responsavel": solicitacao.usuario_responsavel_id,
    }
    form = AtualizarSolicitacaoForm(
        request.POST if request.method == "POST" else None, initial=inicial, solicitacao=solicitacao
    )
    if request.method == "POST":
        if form.is_valid():
            d = form.cleaned_data
            try:
                services.atualizar_solicitacao(
                    solicitacao, usuario=request.user, status=d["status"],
                    prioridade=d["prioridade"], responsavel=d["responsavel"],
                    observacao=d["observacao"],
                )
            except DatabaseError:
                logger.exception("Falha ao atualizar solicitação %s", pk)
                messages.error(request, MSG_FALHA)
            else:
                messages.success(request, "Solicitação atualizada com sucesso!")
                return redirect("solicitacoes:detalhe", pk=solicitacao.pk)
        else:
            messages.error(request, MSG_ERRO_GERAL)
    return render(request, "solicitacoes/atualizar.html", {"form": form, "s": solicitacao})
