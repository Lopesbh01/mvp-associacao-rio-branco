
"""
Cópia de segurança consistente do banco SQLite.

Exemplos:
    python manage.py backup_db
    python manage.py backup_db --destino ./backups --manter 14
"""

import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Gera uma cópia de segurança do banco SQLite."

    def add_arguments(self, parser):
        parser.add_argument(
            "--destino",
            default=str(settings.BASE_DIR / "backups"),
        )
        parser.add_argument(
            "--manter",
            type=int,
            default=30,
            help="Quantidade de cópias a manter.",
        )

    def handle(self, *args, **opts):
        db = settings.DATABASES["default"]

        if "sqlite3" not in db["ENGINE"]:
            raise CommandError("Este comando atende apenas ao SQLite.")

        origem = Path(db["NAME"])

        if not origem.exists():
            raise CommandError(f"Banco não encontrado: {origem}")

        manter = opts["manter"]
        if manter < 1:
            raise CommandError("A quantidade de cópias a manter deve ser pelo menos 1.")

        destino = Path(opts["destino"])
        destino.mkdir(parents=True, exist_ok=True)

        arquivo = destino / (
            f"db-{datetime.now():%Y%m%d-%H%M%S-%f}.sqlite3"
        )

        # closing garante que as duas conexões sejam efetivamente fechadas.
        with closing(sqlite3.connect(origem)) as src:
            with closing(sqlite3.connect(arquivo)) as dst:
                src.backup(dst)

        try:
            arquivo.chmod(0o600)
        except OSError:
            pass

        antigas = sorted(destino.glob("db-*.sqlite3"))[:-manter]

        for antiga in antigas:
            antiga.unlink()

        self.stdout.write(
            self.style.SUCCESS(
                f"Backup criado: {arquivo} (removidos: {len(antigas)})"
            )
        )
