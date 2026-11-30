from django.db import migrations

CATEGORIAS = [
    ("Infraestrutura", "Ruas, calçadas, drenagem e estruturas do bairro"),
    ("Meio Ambiente", "Limpeza, arborização e áreas verdes"),
    ("Manutenção", "Reparos em equipamentos e espaços comuns"),
    ("Esporte e Lazer", "Quadras, praças e atividades de integração"),
    ("Iluminação pública", "Lâmpadas queimadas e pontos sem iluminação"),
    ("Assistência Social", "Apoio, campanhas e encaminhamentos a moradores"),
    ("Outros", "Demandas que não se encaixam nas demais categorias"),
]


def criar(apps, schema_editor):
    Categoria = apps.get_model("solicitacoes", "Categoria")
    for nome, descricao in CATEGORIAS:
        Categoria.objects.get_or_create(nome=nome, defaults={"descricao": descricao})


class Migration(migrations.Migration):
    dependencies = [("solicitacoes", "0001_initial")]
    operations = [migrations.RunPython(criar, migrations.RunPython.noop)]
