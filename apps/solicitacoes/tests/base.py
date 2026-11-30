from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase

from apps.solicitacoes import services
from apps.solicitacoes.models import Categoria, Solicitacao

Usuario = get_user_model()
SENHA = "SenhaDemo123!"


class BaseTestCase(TestCase):
    """Dados mínimos: 2 usuários ativos, 1 inativo e categorias (as 7 vêm da migração)."""

    @classmethod
    def setUpTestData(cls):
        cls.ana = Usuario.objects.create_user("ana@assoc.org.br", SENHA, nome="Ana Souza")
        cls.joao = Usuario.objects.create_user("joao@assoc.org.br", SENHA, nome="João Santos")
        cls.inativo = Usuario.objects.create_user("off@assoc.org.br", SENHA, nome="Inativo", ativo=False)
        cls.admin = Usuario.objects.create_user(
            "adm@assoc.org.br", SENHA, nome="Admin", perfil=Usuario.Perfil.ADMINISTRADOR
        )
        cls.infra = Categoria.objects.get(nome="Infraestrutura")

    def setUp(self):
        cache.clear()  # limpa o contador de tentativas de login

    def logar(self, usuario=None):
        self.client.force_login(usuario or self.ana)

    def dados_validos(self, **extra):
        dados = {
            "nome_solicitante": "Maria Oliveira",
            "contato_solicitante": "(31) 99999-1234",
            "categoria": self.infra.pk,
            "prioridade": "media",
            "usuario_responsavel": self.joao.pk,
            "descricao": "Solicitação de manutenção da iluminação da rua.",
        }
        dados.update(extra)
        return dados

    def criar(self, **extra) -> Solicitacao:
        base = dict(
            nome_solicitante="Maria", contato_solicitante="(31) 99999-1234", descricao="Descrição",
            categoria=self.infra, prioridade="media", usuario_responsavel=self.joao,
        )
        base.update(extra)
        return services.registrar_solicitacao(usuario=self.ana, **base)
