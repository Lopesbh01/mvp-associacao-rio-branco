from django import template

register = template.Library()

_ICONES = {
    "infraestrutura": "bi-bank2",
    "meio ambiente": "bi-tree-fill",
    "manutenção": "bi-wrench-adjustable",
    "manutencao": "bi-wrench-adjustable",
    "esporte e lazer": "bi-trophy-fill",
    "iluminação pública": "bi-lightbulb-fill",
    "iluminacao publica": "bi-lightbulb-fill",
    "assistência social": "bi-heart-fill",
    "assistencia social": "bi-heart-fill",
}


@register.filter
def icone_categoria(categoria):
    """Ícone decorativo da categoria (o nome sempre aparece por extenso)."""
    return _ICONES.get(str(categoria).strip().lower(), "bi-grid-fill")
