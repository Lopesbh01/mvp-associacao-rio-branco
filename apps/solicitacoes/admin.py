from django.contrib import admin

from .models import Categoria, Historico, Solicitacao


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ("nome", "ativa")
    list_filter = ("ativa",)
    search_fields = ("nome",)

    def has_delete_permission(self, request, obj=None):
        # Categorias são desativadas, não excluídas: preserva o histórico.
        return False


class SomenteLeituraAdmin(admin.ModelAdmin):
    """Alterações são feitas pelo sistema (com histórico), nunca direto no admin."""

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Solicitacao)
class SolicitacaoAdmin(SomenteLeituraAdmin):
    list_display = ("codigo", "nome_solicitante", "categoria", "prioridade", "status", "usuario_responsavel")
    list_filter = ("status", "prioridade", "categoria")
    search_fields = ("nome_solicitante", "descricao")


@admin.register(Historico)
class HistoricoAdmin(SomenteLeituraAdmin):
    list_display = ("solicitacao", "acao", "usuario", "data_alteracao")
    list_filter = ("acao",)
