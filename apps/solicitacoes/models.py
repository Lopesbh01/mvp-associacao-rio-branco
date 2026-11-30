"""
Camada Model — entidades Categoria, Solicitação e Histórico.

As regras de negócio que envolvem mais de uma entidade (cadastro, atualização
com histórico) ficam em ``services.py``.
"""
from django.conf import settings
from django.db import models


class Categoria(models.Model):
    nome = models.CharField("Nome", max_length=80, unique=True)
    descricao = models.CharField("Descrição", max_length=200, blank=True)
    ativa = models.BooleanField("Ativa", default=True)

    class Meta:
        verbose_name = "Categoria"
        verbose_name_plural = "Categorias"
        ordering = ["nome"]

    def __str__(self):
        return self.nome


class Solicitacao(models.Model):
    class Prioridade(models.TextChoices):
        BAIXA = "baixa", "Baixa"
        MEDIA = "media", "Média"
        ALTA = "alta", "Alta"

    class Status(models.TextChoices):
        ABERTA = "aberta", "Aberta"
        EM_ANDAMENTO = "em_andamento", "Em andamento"
        AGUARDANDO = "aguardando", "Aguardando"
        CONCLUIDA = "concluida", "Concluída"

    DESCRICAO_MAX = 500

    nome_solicitante = models.CharField("Nome do solicitante", max_length=150)
    contato_solicitante = models.CharField("Contato", max_length=100)
    descricao = models.TextField("Descrição da solicitação", max_length=DESCRICAO_MAX)
    data_registro = models.DateTimeField("Data de registro", auto_now_add=True)
    prioridade = models.CharField(
        "Prioridade", max_length=10, choices=Prioridade.choices, default=Prioridade.MEDIA
    )
    status = models.CharField(
        "Status", max_length=15, choices=Status.choices, default=Status.ABERTA, db_index=True
    )
    # PROTECT: registros e vínculos são preservados (sem exclusão física).
    categoria = models.ForeignKey(
        Categoria, on_delete=models.PROTECT, related_name="solicitacoes", verbose_name="Categoria"
    )
    usuario_responsavel = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
        related_name="solicitacoes_responsavel", verbose_name="Responsável",
    )
    usuario_registro = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name="solicitacoes_registradas", verbose_name="Registrada por",
    )

    class Meta:
        verbose_name = "Solicitação"
        verbose_name_plural = "Solicitações"
        ordering = ["-id"]
        indexes = [models.Index(fields=["categoria", "status"])]

    def __str__(self):
        return f"#{self.codigo} — {self.descricao[:40]}"

    @property
    def codigo(self) -> str:
        """Identificador exibido nas telas (001, 002, ...)."""
        return f"{self.pk:03d}" if self.pk else "—"

    # ---- apresentação: status e prioridade nunca dependem só da cor ----
    _STATUS_VISUAL = {
        Status.ABERTA: ("bi-exclamation-circle-fill", "status-aberta"),
        Status.EM_ANDAMENTO: ("bi-play-circle-fill", "status-andamento"),
        Status.AGUARDANDO: ("bi-clock-fill", "status-aguardando"),
        Status.CONCLUIDA: ("bi-check-circle-fill", "status-concluida"),
    }
    _PRIORIDADE_VISUAL = {
        Prioridade.ALTA: ("bi-exclamation-triangle-fill", "prio-alta"),
        Prioridade.MEDIA: ("bi-exclamation-circle", "prio-media"),
        Prioridade.BAIXA: ("bi-check-lg", "prio-baixa"),
    }

    @property
    def status_icone(self):
        return self._STATUS_VISUAL[self.status][0]

    @property
    def status_classe(self):
        return self._STATUS_VISUAL[self.status][1]

    @property
    def prioridade_icone(self):
        return self._PRIORIDADE_VISUAL[self.prioridade][0]

    @property
    def prioridade_classe(self):
        return self._PRIORIDADE_VISUAL[self.prioridade][1]


class Historico(models.Model):
    """Registro imutável das alterações feitas nas solicitações (RF-06)."""

    solicitacao = models.ForeignKey(
        Solicitacao, on_delete=models.PROTECT, related_name="historico"
    )
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="alteracoes"
    )
    data_alteracao = models.DateTimeField("Data e hora", auto_now_add=True)
    acao = models.CharField("Ação", max_length=120)
    status_anterior = models.CharField(
        "Status anterior", max_length=15, choices=Solicitacao.Status.choices, blank=True
    )
    status_novo = models.CharField(
        "Status novo", max_length=15, choices=Solicitacao.Status.choices, blank=True
    )
    observacao = models.TextField("Observação", blank=True)

    class Meta:
        verbose_name = "Histórico"
        verbose_name_plural = "Históricos"
        ordering = ["-data_alteracao", "-id"]

    def __str__(self):
        return f"{self.solicitacao_id} — {self.acao}"

    def save(self, *args, **kwargs):
        if self.pk:
            raise PermissionError("Registros de histórico não podem ser editados.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionError("Registros de histórico não podem ser excluídos.")
