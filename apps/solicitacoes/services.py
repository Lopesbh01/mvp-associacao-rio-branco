"""
Regras de negócio do MVP (camada Model).

Toda alteração em uma solicitação e o respectivo registro no histórico ocorrem
na mesma transação: ou tudo é gravado, ou nada é (RNF02 — A10).
"""
from django.db import transaction

from .models import Historico, Solicitacao


@transaction.atomic
def registrar_solicitacao(*, usuario, **dados) -> Solicitacao:
    """Cria a solicitação com status inicial 'Aberta' e registra no histórico."""
    solicitacao = Solicitacao.objects.create(
        usuario_registro=usuario,
        status=Solicitacao.Status.ABERTA,
        **dados,
    )
    Historico.objects.create(
        solicitacao=solicitacao,
        usuario=usuario,
        acao="Solicitação registrada",
        status_novo=Solicitacao.Status.ABERTA,
    )
    return solicitacao


@transaction.atomic
def atualizar_solicitacao(
    solicitacao: Solicitacao, *, usuario, status, prioridade, responsavel, observacao=""
) -> list[Historico]:
    """
    Aplica as alterações e gera um registro de histórico para cada mudança
    (status, prioridade, responsável) ou para a observação informada.
    Retorna a lista de registros criados (vazia se nada mudou).
    """
    observacao = (observacao or "").strip()
    registros: list[dict] = []

    if status != solicitacao.status:
        registros.append({
            "acao": "Alteração de status",
            "status_anterior": solicitacao.status,
            "status_novo": status,
        })
        solicitacao.status = status

    if prioridade != solicitacao.prioridade:
        antiga = solicitacao.get_prioridade_display()
        solicitacao.prioridade = prioridade
        registros.append({
            "acao": "Alteração de prioridade",
            "observacao": f"De {antiga} para {solicitacao.get_prioridade_display()}.",
        })

    responsavel_id = responsavel.pk if responsavel else None
    if responsavel_id != solicitacao.usuario_responsavel_id:
        anterior = solicitacao.usuario_responsavel.nome if solicitacao.usuario_responsavel else "ninguém"
        solicitacao.usuario_responsavel = responsavel
        novo = responsavel.nome if responsavel else "ninguém"
        registros.append({
            "acao": "Alteração de responsável",
            "observacao": f"De {anterior} para {novo}.",
        })

    if observacao:
        if registros:
            extra = registros[0].get("observacao")
            registros[0]["observacao"] = f"{extra} {observacao}".strip() if extra else observacao
        else:
            registros.append({"acao": "Observação registrada", "observacao": observacao})

    if not registros:
        return []

    solicitacao.save()
    return [
        Historico.objects.create(solicitacao=solicitacao, usuario=usuario, **dados)
        for dados in registros
    ]
