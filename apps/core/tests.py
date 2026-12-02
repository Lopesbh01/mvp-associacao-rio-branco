
from contextlib import closing
import io
import sqlite3
import tempfile
from pathlib import Path

from django.contrib.auth import get_user_model
from django.conf import settings
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.core.management.base import CommandError
from unittest.mock import patch


class InicioTests(TestCase):
    def test_menu_inicial_exibe_opcoes_e_orientacao(self):
        u = get_user_model().objects.create_user(
            "a@a.org",
            "SenhaDemo123!",
            nome="Ana Souza",
        )
        self.client.force_login(u)

        r = self.client.get(reverse("core:inicio"))

        for txt in (
            "Nova Solicitação",
            "Consultar Solicitações",
            "Sair",
            "Selecione uma opção para começar:",
            "Olá, Ana",
            "Sistema seguro",
        ):
            self.assertContains(r, txt)


class BackupTests(TestCase):
    def test_backup_gera_copia_consistente_e_respeita_limite(self):
        with tempfile.TemporaryDirectory() as pasta:
            banco = Path(pasta) / "origem.sqlite3"

            with closing(sqlite3.connect(banco)) as con:
                con.execute("create table t (x integer)")
                con.execute("insert into t values (42)")
                con.commit()

            bancos = {
                "default": {
                    **settings.DATABASES["default"],
                    "NAME": str(banco),
                }
            }

            destino = Path(pasta) / "copias"

            with override_settings(DATABASES=bancos):
                for _ in range(3):
                    call_command(
                        "backup_db",
                        destino=str(destino),
                        manter=2,
                        stdout=io.StringIO(),
                    )

            copias = sorted(destino.glob("db-*.sqlite3"))

            self.assertEqual(len(copias), 2)

            with closing(sqlite3.connect(copias[-1])) as con:
                resultado = con.execute(
                    "select x from t"
                ).fetchone()

            self.assertEqual(resultado, (42,))

    def test_backup_rejeita_banco_que_nao_seja_sqlite(self):
        bancos = {
            "default": {
                **settings.DATABASES["default"],
                "ENGINE": "django.db.backends.postgresql",
            }
        }

        with override_settings(DATABASES=bancos):
            with self.assertRaisesRegex(CommandError, "apenas ao SQLite"):
                call_command("backup_db")

    def test_backup_rejeita_banco_de_origem_inexistente(self):
        with tempfile.TemporaryDirectory() as pasta:
            banco = Path(pasta) / "inexistente.sqlite3"
            bancos = {
                "default": {
                    **settings.DATABASES["default"],
                    "NAME": str(banco),
                }
            }

            with override_settings(DATABASES=bancos):
                with self.assertRaisesRegex(CommandError, "Banco não encontrado"):
                    call_command("backup_db")

    def test_backup_rejeita_quantidade_de_copias_menor_que_um(self):
        with tempfile.TemporaryDirectory() as pasta:
            banco = Path(pasta) / "origem.sqlite3"

            with closing(sqlite3.connect(banco)):
                pass

            bancos = {
                "default": {
                    **settings.DATABASES["default"],
                    "NAME": str(banco),
                }
            }

            with override_settings(DATABASES=bancos):
                with self.assertRaisesRegex(CommandError, "pelo menos 1"):
                    call_command(
                        "backup_db",
                        destino=str(Path(pasta) / "copias"),
                        manter=0,
                    )

    def test_backup_continua_quando_falha_alteracao_de_permissao(self):
        with tempfile.TemporaryDirectory() as pasta:
            banco = Path(pasta) / "origem.sqlite3"

            with closing(sqlite3.connect(banco)) as con:
                con.execute("CREATE TABLE teste (valor INTEGER)")
                con.execute("INSERT INTO teste VALUES (42)")
                con.commit()

            destino = Path(pasta) / "copias"
            bancos = {
                "default": {
                    **settings.DATABASES["default"],
                    "NAME": str(banco),
                }
            }

            with override_settings(DATABASES=bancos):
                with patch("pathlib.Path.chmod", side_effect=OSError):
                    call_command(
                        "backup_db",
                        destino=str(destino),
                        manter=2,
                        stdout=io.StringIO(),
                    )

            copias = list(destino.glob("db-*.sqlite3"))
            self.assertEqual(len(copias), 1)
            self.assertTrue(copias[0].exists())

