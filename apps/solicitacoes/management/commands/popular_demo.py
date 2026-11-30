"""
Popula o banco com DADOS FICTÍCIOS para demonstração, homologação e testes de
desempenho (RNF03: 100 solicitações, 20 por página).

Uso:
    python manage.py popular_demo               # 5 registros como no protótipo
    python manage.py popular_demo --volume 100  # base de teste de desempenho

Nunca use em produção: cria usuários com senha conhecida. Por segurança, o
comando se recusa a rodar com DEBUG=False, salvo com --forcar.
"""
import random

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from apps.solicitacoes import services
from apps.solicitacoes.models import Categoria, Solicitacao

SENHA_DEMO = "SenhaDemo123!"

USUARIOS = [
    ("colaborador@associacao.org.br", "Colaborador Demonstração", "colaborador"),
    ("joao.santos@associacao.org.br", "João Santos", "colaborador"),
    ("maria.oliveira@associacao.org.br", "Maria Oliveira", "colaborador"),
    ("carlos.pereira@associacao.org.br", "Carlos Pereira", "colaborador"),
    ("ana.souza@associacao.org.br", "Ana Souza", "colaborador"),
]

# (descrição, categoria, prioridade, responsável, status final) — igual ao protótipo
PROTOTIPO = [
    ("Manutenção da iluminação da praça central", "Infraestrutura", "alta", "João Santos", "aberta"),
    ("Limpeza da área comum", "Meio Ambiente", "media", "Maria Oliveira", "em_andamento"),
    ("Reparo no portão principal", "Manutenção", "baixa", "Carlos Pereira", "concluida"),
    ("Pintura da quadra", "Esporte e Lazer", "media", "Ana Souza", "aguardando"),
    ("Troca de lâmpadas na rua", "Infraestrutura", "alta", "João Santos", "aberta"),
]

DESCRICOES = [
    "Buraco na rua em frente ao número {n}", "Lâmpada queimada na esquina da rua {n}",
    "Limpeza do terreno baldio da quadra {n}", "Poda de árvore na calçada {n}",
    "Reparo em banco da praça", "Entulho acumulado na rua {n}",
    "Pintura de faixa de pedestres", "Vazamento na calçada próxima ao lote {n}",
    "Manutenção do playground", "Mato alto no canteiro central",
]


class Command(BaseCommand):
    help = "Cria dados fictícios de demonstração (somente para desenvolvimento/homologação)."

    def add_arguments(self, parser):
        parser.add_argument("--volume", type=int, default=0,
                            help="Quantidade adicional de solicitações fictícias aleatórias.")
        parser.add_argument("--forcar", action="store_true",
                            help="Permite executar com DEBUG=False (não recomendado).")

    def handle(self, *args, **opts):
        if not settings.DEBUG and not opts["forcar"]:
            raise CommandError("Recusado: DEBUG=False. Este comando cria usuários com senha pública.")

        Usuario = get_user_model()
        usuarios = {}
        for email, nome, perfil in USUARIOS:
            u, criado = Usuario.objects.get_or_create(email=email, defaults={"nome": nome, "perfil": perfil})
            if criado:
                u.set_password(SENHA_DEMO)
                u.save()
            usuarios[nome] = u

        categorias = {c.nome: c for c in Categoria.objects.all()}
        registrador = usuarios["Colaborador Demonstração"]
        criadas = 0

        if not Solicitacao.objects.exists():
            for desc, cat, prio, resp, status in PROTOTIPO:
                s = services.registrar_solicitacao(
                    usuario=registrador, nome_solicitante="Maria Oliveira", contato_solicitante="(31) 99999-1234",
                    descricao=desc, categoria=categorias[cat], prioridade=prio, usuario_responsavel=usuarios[resp],
                )
                if status != "aberta":
                    services.atualizar_solicitacao(
                        s, usuario=usuarios[resp], status=status, prioridade=prio,
                        responsavel=usuarios[resp], observacao="Dado fictício de demonstração.",
                    )
                criadas += 1

        rnd = random.Random(42)
        cats = list(categorias.values())
        for i in range(opts["volume"]):
            resp = rnd.choice(list(usuarios.values()))
            s = services.registrar_solicitacao(
                usuario=registrador, nome_solicitante=f"Morador Fictício {i + 1}",
                contato_solicitante=f"(31) 9{rnd.randint(1000, 9999)}-{rnd.randint(1000, 9999)}",
                descricao=rnd.choice(DESCRICOES).format(n=rnd.randint(1, 300)),
                categoria=rnd.choice(cats), prioridade=rnd.choice(["baixa", "media", "alta"]),
                usuario_responsavel=resp,
            )
            status = rnd.choice(["aberta", "aberta", "em_andamento", "aguardando", "concluida"])
            if status != "aberta":
                services.atualizar_solicitacao(
                    s, usuario=resp, status=status, prioridade=s.prioridade, responsavel=resp
                )
            criadas += 1

        self.stdout.write(self.style.SUCCESS(
            f"Dados fictícios prontos ({criadas} solicitações criadas). "
            f"Login de teste: colaborador@associacao.org.br / {SENHA_DEMO}"
        ))
