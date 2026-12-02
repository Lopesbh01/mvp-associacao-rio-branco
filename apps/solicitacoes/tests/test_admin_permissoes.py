
from django.contrib import admin
from django.test import RequestFactory, TestCase

from apps.solicitacoes.models import Categoria, Historico, Solicitacao


class SolicitacoesAdminPermissoesTests(TestCase):
    def setUp(self):
        self.request = RequestFactory().get("/admin/")

    def test_categoria_nao_pode_ser_excluida(self):
        categoria_admin = admin.site._registry[Categoria]

        self.assertFalse(
            categoria_admin.has_delete_permission(self.request)
        )

    def test_solicitacao_e_somente_leitura(self):
        solicitacao_admin = admin.site._registry[Solicitacao]

        self.assertFalse(
            solicitacao_admin.has_add_permission(self.request)
        )
        self.assertFalse(
            solicitacao_admin.has_change_permission(self.request)
        )
        self.assertFalse(
            solicitacao_admin.has_delete_permission(self.request)
        )

    def test_historico_e_somente_leitura(self):
        historico_admin = admin.site._registry[Historico]

        self.assertFalse(
            historico_admin.has_add_permission(self.request)
        )
        self.assertFalse(
            historico_admin.has_change_permission(self.request)
        )
        self.assertFalse(
            historico_admin.has_delete_permission(self.request)
        )
