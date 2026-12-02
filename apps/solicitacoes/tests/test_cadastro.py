"""RF-02 (cadastro), RF-06 (histórico) e RF-07 (responsável)."""
from django.urls import reverse
from django.db import DatabaseError

from apps.solicitacoes.models import Historico, Solicitacao

from .base import BaseTestCase


class CadastroTests(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.logar()
        self.url = reverse("solicitacoes:nova")

    def test_cadastro_valido_define_status_aberta_data_e_historico(self):
        resp = self.client.post(self.url, self.dados_validos(), follow=True)
        self.assertRedirects(resp, reverse("solicitacoes:lista"))
        self.assertContains(resp, "Solicitação cadastrada com sucesso!")
        s = Solicitacao.objects.get()
        self.assertEqual(s.status, Solicitacao.Status.ABERTA)
        self.assertIsNotNone(s.data_registro)
        self.assertEqual(s.usuario_registro, self.ana)
        self.assertEqual(s.usuario_responsavel, self.joao)
        self.assertEqual(s.codigo, "001")
        h = Historico.objects.get(solicitacao=s)
        self.assertEqual((h.acao, h.status_novo, h.usuario), ("Solicitação registrada", "aberta", self.ana))

    def test_campos_obrigatorios_sao_validados_no_servidor(self):
        resp = self.client.post(self.url, {})
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Verifique os campos destacados e corrija as informações.")
        for erro in ("Informe o nome do solicitante.", "Informe um contato para retorno.",
                     "Selecione uma categoria.", "Descreva a solicitação.",
                     "Selecione o responsável pelo atendimento."):
            self.assertContains(resp, erro)
        self.assertEqual(Solicitacao.objects.count(), 0)

    def test_descricao_acima_de_500_caracteres_e_rejeitada(self):
        resp = self.client.post(self.url, self.dados_validos(descricao="x" * 501))
        self.assertContains(resp, "no máximo 500 caracteres")
        self.assertEqual(Solicitacao.objects.count(), 0)

    def test_contato_invalido_e_rejeitado_e_email_ou_telefone_aceitos(self):
        resp = self.client.post(self.url, self.dados_validos(contato_solicitante="abc"))
        self.assertContains(resp, "Informe um telefone com DDD")
        self.client.post(self.url, self.dados_validos(contato_solicitante="maria@exemplo.com"))
        self.client.post(self.url, self.dados_validos(contato_solicitante="31 99999-1234"))
        self.assertEqual(Solicitacao.objects.count(), 2)

    def test_html_e_script_sao_rejeitados(self):
        resp = self.client.post(self.url, self.dados_validos(descricao="<script>alert(1)</script>"))
        self.assertContains(resp, "Use apenas texto simples")
        self.assertEqual(Solicitacao.objects.count(), 0)

    def test_prioridade_fora_dos_valores_definidos_e_rejeitada(self):
        resp = self.client.post(self.url, self.dados_validos(prioridade="urgentissima"))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(Solicitacao.objects.count(), 0)

    def test_categoria_inativa_e_usuario_inativo_nao_podem_ser_usados(self):
        self.infra.ativa = False
        self.infra.save()
        self.client.post(self.url, self.dados_validos())
        self.assertEqual(Solicitacao.objects.count(), 0)
        self.infra.ativa = True
        self.infra.save()
        self.client.post(self.url, self.dados_validos(usuario_responsavel=self.inativo.pk))
        self.assertEqual(Solicitacao.objects.count(), 0)

    def test_formulario_tem_rotulos_associados_e_obrigatorios_indicados(self):
        resp = self.client.get(self.url)
        for campo in ("id_nome_solicitante", "id_contato_solicitante", "id_categoria",
                      "id_prioridade", "id_usuario_responsavel", "id_descricao"):
            self.assertContains(resp, f'for="{campo}"')
        self.assertContains(resp, "Salvar Solicitação")
        self.assertContains(resp, "Cancelar")

    def test_sql_injection_e_tratado_como_texto_comum(self):
        texto = "Robert'); DROP TABLE solicitacoes_solicitacao;--"
        self.client.post(self.url, self.dados_validos(nome_solicitante=texto))
        self.assertEqual(Solicitacao.objects.get().nome_solicitante, texto)
        resp = self.client.get(reverse("solicitacoes:lista"), {"q": "' OR 1=1 --"})
        self.assertEqual(resp.status_code, 200)

    def test_conteudo_html_no_banco_e_exibido_como_texto(self):
        s = self.criar(descricao="<script>alert('x')</script><b>negrito</b>")
        for nome in ("solicitacoes:lista", "solicitacoes:detalhe"):
            kw = {"pk": s.pk} if nome.endswith("detalhe") else {}
            resp = self.client.get(reverse(nome, kwargs=kw))
            self.assertNotContains(resp, "<script>alert")
            self.assertNotContains(resp, "<b>negrito</b>")
            self.assertContains(resp, "&lt;script&gt;")

    def test_falha_ao_gravar_historico_desfaz_o_cadastro(self):
        from unittest import mock
        with mock.patch("apps.solicitacoes.services.Historico.objects.create", side_effect=Exception("falha")):
            with self.assertRaises(Exception):
                self.client.raise_request_exception = True
                self.client.post(self.url, self.dados_validos())
        self.assertEqual(Solicitacao.objects.count(), 0)  # transação atômica

    def test_representacao_textual_da_solicitacao(self):
        solicitacao = self.criar(
            descricao="Solicitação para teste da representação textual."
        )

        self.assertEqual(
            str(solicitacao),
            f"#{solicitacao.pk:03d} — {solicitacao.descricao[:40]}",
        )

    def test_representacao_textual_do_historico(self):
        solicitacao = self.criar()

        historico = Historico.objects.get(solicitacao=solicitacao)

        self.assertEqual(
            str(historico),
            f"{solicitacao.pk} — {historico.acao}",
        )

    def test_falha_de_banco_ao_cadastrar_exibe_mensagem_de_erro(self):
        from unittest import mock

        with mock.patch(
            "apps.solicitacoes.views.services.registrar_solicitacao",
            side_effect=DatabaseError("falha simulada"),
        ):
            resp = self.client.post(self.url, self.dados_validos())

        self.assertEqual(resp.status_code, 200)
        self.assertContains(
            resp,
            "Não foi possível concluir a operação. Tente novamente.",
        )
        self.assertEqual(Solicitacao.objects.count(), 0)