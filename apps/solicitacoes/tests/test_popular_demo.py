
from io import StringIO
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command, CommandError
from django.test import TestCase, override_settings

from apps.solicitacoes.models import Categoria, Solicitacao


@override_settings(DEBUG=True)
class PopularDemoCommandTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        # Garante as categorias necessárias ao comando.
        nomes = [
            "Infraestrutura",
            "Meio Ambiente",
            "Manutenção",
            "Esporte e Lazer",
            "Iluminação pública",
            "Assistência Social",
            "Outros",
        ]
        for nome in nomes:
            Categoria.objects.get_or_create(nome=nome)

    def executar_comando(self, *args, **kwargs):
        saida = StringIO()
        call_command(
            "popular_demo",
            *args,
            stdout=saida,
            **kwargs,
        )
        return saida.getvalue()

    @patch("apps.solicitacoes.management.commands.popular_demo.settings.DEBUG", False)
    def test_recusa_execucao_com_debug_falso_sem_forcar(self):
        with self.assertRaises(CommandError):
            call_command("popular_demo")

    def test_cria_usuarios_e_solicitacoes_prototipo(self):
        saida = self.executar_comando()

        Usuario = get_user_model()

        self.assertEqual(Usuario.objects.count(), 5)
        self.assertEqual(Solicitacao.objects.count(), 5)
        self.assertIn("5 solicitações criadas", saida)

    def test_nao_altera_senha_de_usuario_existente(self):
        Usuario = get_user_model()
        usuario = Usuario.objects.create_user(
            email="colaborador@associacao.org.br",
            password="SenhaOriginal123!",
            nome="Colaborador Existente",
            perfil="colaborador",
        )

        self.executar_comando()

        usuario.refresh_from_db()
        self.assertTrue(usuario.check_password("SenhaOriginal123!"))

    def test_cria_volume_adicional_de_solicitacoes(self):
        saida = self.executar_comando(volume=3)

        self.assertEqual(Solicitacao.objects.count(), 8)
        self.assertIn("8 solicitações criadas", saida)

    def test_nao_duplica_prototipo_quando_ja_existirem_solicitacoes(self):
        self.executar_comando()

        quantidade_anterior = Solicitacao.objects.count()

        saida = self.executar_comando()

        self.assertEqual(Solicitacao.objects.count(), quantidade_anterior)
        self.assertIn("0 solicitações criadas", saida)

    def test_volume_adicional_funciona_com_prototipo_existente(self):
        self.executar_comando()

        saida = self.executar_comando(volume=2)

        self.assertEqual(Solicitacao.objects.count(), 7)
        self.assertIn("2 solicitações criadas", saida)

