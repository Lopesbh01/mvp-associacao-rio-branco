"""RF-03 (consulta), RF-04 (filtros), RF-08 (indicadores) e paginação."""
from django.urls import reverse

from apps.solicitacoes.models import Categoria, Solicitacao

from .base import BaseTestCase


class ConsultaTests(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.logar()
        self.url = reverse("solicitacoes:lista")
        self.meio = Categoria.objects.get(nome="Meio Ambiente")

    def test_lista_exibe_campos_exigidos(self):
        s = self.criar(descricao="Troca de lâmpadas na rua", prioridade="alta")
        resp = self.client.get(self.url)
        self.assertContains(resp, "001")
        self.assertContains(resp, "Troca de lâmpadas na rua")
        self.assertContains(resp, "Infraestrutura")
        self.assertContains(resp, "Alta")
        self.assertContains(resp, "João Santos")
        self.assertContains(resp, "Aberta")
        self.assertContains(resp, reverse("solicitacoes:detalhe", args=[s.pk]))
        self.assertContains(resp, reverse("solicitacoes:atualizar", args=[s.pk]))
        self.assertContains(resp, "Mostrando 1 a 1 de 1 registros")

    def test_filtro_por_status_e_categoria(self):
        a = self.criar(descricao="Aberta infra")
        b = self.criar(descricao="Andamento meio", categoria=self.meio)
        Solicitacao.objects.filter(pk=b.pk).update(status="em_andamento")
        resp = self.client.get(self.url, {"status": "em_andamento"})
        self.assertContains(resp, "Andamento meio")
        self.assertNotContains(resp, "Aberta infra")
        resp = self.client.get(self.url, {"categoria": self.infra.pk})
        self.assertContains(resp, "Aberta infra")
        self.assertNotContains(resp, "Andamento meio")
        resp = self.client.get(self.url, {"categoria": self.meio.pk, "status": "aberta"})
        self.assertNotContains(resp, "Aberta infra")
        self.assertNotContains(resp, "Andamento meio")
        self.assertContains(resp, "Nenhuma solicitação encontrada")
        resp = self.client.get(self.url)  # retorna a todas
        self.assertContains(resp, "Aberta infra"); self.assertContains(resp, "Andamento meio")

    def test_pesquisa_por_descricao(self):
        self.criar(descricao="Poda de árvore"); self.criar(descricao="Buraco na rua")
        resp = self.client.get(self.url, {"q": "poda"})
        self.assertContains(resp, "Poda de árvore"); self.assertNotContains(resp, "Buraco na rua")

    def test_indicadores_refletem_os_registros(self):
        for st in ("aberta", "aberta", "em_andamento", "aguardando", "concluida"):
            s = self.criar(); Solicitacao.objects.filter(pk=s.pk).update(status=st)
        ind = self.client.get(self.url).context["indicadores"]
        self.assertEqual(ind, {"total": 5, "abertas": 2, "andamento": 1, "aguardando": 1, "concluidas": 1})

    def test_paginacao_de_20_registros(self):
        for i in range(45):
            self.criar(descricao=f"Item {i}")
        r1 = self.client.get(self.url)
        self.assertEqual(len(r1.context["pagina"]), 20)
        self.assertContains(r1, "Mostrando 1 a 20 de 45 registros")
        r3 = self.client.get(self.url, {"pagina": 3})
        self.assertEqual(len(r3.context["pagina"]), 5)
        self.assertContains(r3, "Mostrando 41 a 45 de 45 registros")

    def test_status_com_texto_e_simbolo_nao_so_cor(self):
        s = self.criar()
        for st, rotulo in Solicitacao.Status.choices:
            Solicitacao.objects.filter(pk=s.pk).update(status=st)
            resp = self.client.get(self.url)
            self.assertContains(resp, rotulo)
            self.assertContains(resp, "bi-")  # símbolo

    def test_detalhe_exibe_dados_e_historico_e_404_generico(self):
        s = self.criar()
        resp = self.client.get(reverse("solicitacoes:detalhe", args=[s.pk]))
        self.assertContains(resp, "Solicitação registrada")
        self.assertContains(resp, "Maria")
        resp = self.client.get(reverse("solicitacoes:detalhe", args=[9999]))
        self.assertEqual(resp.status_code, 404)
        self.assertNotContains(resp, "Traceback", status_code=404)
