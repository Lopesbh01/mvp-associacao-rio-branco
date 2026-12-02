
"""RF-05 (status), RF-06 (histórico automático) e RF-07 (responsável)."""
from apps.solicitacoes import services
from django.urls import reverse
from django.db import DatabaseError

from apps.solicitacoes.models import Historico, Solicitacao

from .base import BaseTestCase


class AtualizacaoTests(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.logar(self.admin)
        self.s = self.criar()
        self.url = reverse("solicitacoes:atualizar", args=[self.s.pk])

    def dados(self, **extra):
        d = {
            "status": "aberta",
            "prioridade": "media",
            "responsavel": self.joao.pk,
            "observacao": "",
        }
        d.update(extra)
        return d

    def test_alteracao_de_status_grava_novo_status_e_historico_completo(self):
        resp = self.client.post(
            self.url, self.dados(status="em_andamento"), follow=True
        )
        self.assertContains(resp, "Solicitação atualizada com sucesso!")
        self.s.refresh_from_db()
        self.assertEqual(self.s.status, "em_andamento")
        h = Historico.objects.filter(acao="Alteração de status").get()
        self.assertEqual(
            (h.solicitacao, h.status_anterior, h.status_novo, h.usuario),
            (self.s, "aberta", "em_andamento", self.admin),
        )
        self.assertIsNotNone(h.data_alteracao)

    def test_atribuicao_de_responsavel_e_prioridade_geram_historico(self):
        self.client.post(
            self.url, self.dados(responsavel=self.ana.pk, prioridade="alta")
        )
        self.s.refresh_from_db()
        self.assertEqual(self.s.usuario_responsavel, self.ana)
        self.assertEqual(self.s.prioridade, "alta")
        acoes = set(
            Historico.objects.filter(solicitacao=self.s).values_list(
                "acao", flat=True
            )
        )
        self.assertTrue(
            {"Alteração de responsável", "Alteração de prioridade"} <= acoes
        )

    def test_somente_valores_validos_de_status(self):
        resp = self.client.post(self.url, self.dados(status="inventado"))
        self.assertEqual(resp.status_code, 200)
        self.s.refresh_from_db()
        self.assertEqual(self.s.status, "aberta")

    def test_responsavel_inativo_nao_pode_ser_atribuido(self):
        self.client.post(self.url, self.dados(responsavel=self.inativo.pk))
        self.s.refresh_from_db()
        self.assertEqual(self.s.usuario_responsavel, self.joao)

    def test_sem_alteracao_retorna_erro_e_nao_gera_historico(self):
        antes = Historico.objects.count()
        resp = self.client.post(self.url, self.dados())
        self.assertContains(resp, "Nenhuma alteração foi informada")
        self.assertEqual(Historico.objects.count(), antes)

    def test_apenas_observacao_gera_registro(self):
        self.client.post(
            self.url, self.dados(observacao="Morador contatado.")
        )
        h = Historico.objects.get(acao="Observação registrada")
        self.assertEqual(h.observacao, "Morador contatado.")

    def test_conclusao_mantem_registro_sem_exclusao(self):
        self.client.post(self.url, self.dados(status="concluida"))
        self.assertTrue(
            Solicitacao.objects.filter(
                pk=self.s.pk, status="concluida"
            ).exists()
        )

    def test_colaborador_nao_pode_acessar_atualizacao(self):
        self.client.force_login(self.joao)
        resp = self.client.get(self.url)
        self.assertEqual(resp.status_code, 403)

    def test_colaborador_nao_pode_atualizar_por_post(self):
        self.client.force_login(self.joao)
        status_anterior = self.s.status
        prioridade_anterior = self.s.prioridade
        responsavel_anterior = self.s.usuario_responsavel_id
        historicos_antes = Historico.objects.count()

        resp = self.client.post(
            self.url, self.dados(status="em_andamento", prioridade="alta")
        )

        self.assertEqual(resp.status_code, 403)
        self.s.refresh_from_db()
        self.assertEqual(self.s.status, status_anterior)
        self.assertEqual(self.s.prioridade, prioridade_anterior)
        self.assertEqual(
            self.s.usuario_responsavel_id, responsavel_anterior
        )
        self.assertEqual(Historico.objects.count(), historicos_antes)

    def test_historico_e_imutavel(self):
        h = Historico.objects.first()
        h.acao = "adulterado"
        with self.assertRaises(PermissionError):
            h.save()
        with self.assertRaises(PermissionError):
            h.delete()

    def test_servico_retorna_lista_vazia_quando_nao_ha_alteracoes(self):
        historicos_antes = Historico.objects.count()

        resultado = services.atualizar_solicitacao(
            self.s,
            usuario=self.admin,
            status=self.s.status,
            prioridade=self.s.prioridade,
            responsavel=self.joao,
            observacao="",
        )

        self.assertEqual(resultado, [])
        self.assertEqual(Historico.objects.count(), historicos_antes)

    def test_falha_de_banco_ao_atualizar_exibe_mensagem_de_erro(self):
        from unittest import mock

        with mock.patch(
            "apps.solicitacoes.views.services.atualizar_solicitacao",
            side_effect=DatabaseError("falha simulada"),
        ):
            resp = self.client.post(
                self.url,
                self.dados(status="em_andamento"),
            )

        self.assertEqual(resp.status_code, 200)
        self.assertContains(
            resp,
            "Não foi possível concluir a operação. Tente novamente.",
        )