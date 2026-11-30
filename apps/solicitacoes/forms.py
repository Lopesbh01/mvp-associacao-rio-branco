"""Formulários e validações no servidor (RNF02) — Django Forms e Validators."""
import re

from django import forms
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError

from .models import Categoria, Solicitacao

Usuario = get_user_model()

_TAG_HTML = re.compile(r"<[^>]*>|</")
_EMAIL = re.compile(r"^[^@\s<>]+@[^@\s<>]+\.[^@\s<>]+$")

MSG_ERRO_GERAL = "Verifique os campos destacados e corrija as informações."


def sem_html(valor: str) -> str:
    """Aceita somente texto simples: rejeita marcações HTML/JavaScript."""
    if _TAG_HTML.search(valor or ""):
        raise ValidationError(
            "Use apenas texto simples, sem marcações como < ou >.", code="html"
        )
    return valor


def validar_contato(valor: str) -> str:
    """Contato pode ser telefone brasileiro (10 ou 11 dígitos) ou e-mail."""
    valor = (valor or "").strip()
    if _EMAIL.match(valor):
        return valor
    digitos = re.sub(r"\D", "", valor)
    if re.fullmatch(r"[\d\s()+\-.]+", valor) and len(digitos) in (10, 11, 12, 13):
        return valor
    raise ValidationError(
        "Informe um telefone com DDD, por exemplo (31) 99999-1234, ou um e-mail válido.",
        code="contato",
    )


class AcessivelMixin:
    """Liga cada campo com erro à sua mensagem (aria-invalid / aria-describedby)."""

    def full_clean(self):
        super().full_clean()
        for nome in self.errors:
            if nome in self.fields:
                attrs = self.fields[nome].widget.attrs
                attrs["aria-invalid"] = "true"
                attrs["aria-describedby"] = f"erro_{self[nome].html_name}"


class SolicitacaoForm(AcessivelMixin, forms.ModelForm):
    """Tela 2 — Nova Solicitação (RF-02 e RF-07)."""

    class Meta:
        model = Solicitacao
        fields = [
            "nome_solicitante", "contato_solicitante", "categoria",
            "prioridade", "usuario_responsavel", "descricao",
        ]
        labels = {
            "nome_solicitante": "Nome do Solicitante",
            "contato_solicitante": "Contato",
            "categoria": "Categoria",
            "prioridade": "Prioridade",
            "usuario_responsavel": "Responsável",
            "descricao": "Descrição da Solicitação",
        }
        widgets = {
            "nome_solicitante": forms.TextInput(attrs={"autocomplete": "off", "maxlength": 150}),
            "contato_solicitante": forms.TextInput(
                attrs={"inputmode": "tel", "placeholder": "(31) 99999-1234", "autocomplete": "off",
                       "data-mascara": "contato"}
            ),
            "descricao": forms.Textarea(
                attrs={"rows": 3, "maxlength": Solicitacao.DESCRICAO_MAX, "data-contador": "500"}
            ),
        }
        error_messages = {
            "nome_solicitante": {"required": "Informe o nome do solicitante."},
            "contato_solicitante": {"required": "Informe um contato para retorno."},
            "descricao": {
                "required": "Descreva a solicitação.",
                "max_length": "A descrição pode ter no máximo 500 caracteres.",
            },
            "categoria": {"required": "Selecione uma categoria."},
            "prioridade": {"required": "Selecione a prioridade."},
            "usuario_responsavel": {"required": "Selecione o responsável pelo atendimento."},
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Somente categorias ativas e usuários ativos podem ser selecionados.
        self.fields["categoria"].queryset = Categoria.objects.filter(ativa=True)
        self.fields["categoria"].empty_label = "Selecione uma categoria"
        self.fields["usuario_responsavel"].queryset = Usuario.objects.filter(ativo=True).order_by("nome")
        self.fields["usuario_responsavel"].empty_label = "Selecione o responsável"
        self.fields["usuario_responsavel"].required = True
        self.fields["prioridade"].choices = Solicitacao.Prioridade.choices
        self.fields["usuario_responsavel"].label_from_instance = lambda u: u.nome

    def clean_nome_solicitante(self):
        return sem_html(self.cleaned_data["nome_solicitante"].strip())

    def clean_contato_solicitante(self):
        return validar_contato(sem_html(self.cleaned_data["contato_solicitante"]))

    def clean_descricao(self):
        return sem_html(self.cleaned_data["descricao"].strip())


class AtualizarSolicitacaoForm(AcessivelMixin, forms.Form):
    """Atualização do andamento (RF-05, RF-07)."""

    status = forms.ChoiceField(label="Status", choices=Solicitacao.Status.choices)
    prioridade = forms.ChoiceField(label="Prioridade", choices=Solicitacao.Prioridade.choices)
    responsavel = forms.ModelChoiceField(
        label="Responsável", queryset=Usuario.objects.none(), required=False,
        empty_label="Sem responsável",
    )
    observacao = forms.CharField(
        label="Observação (opcional)", required=False, max_length=500,
        widget=forms.Textarea(attrs={"rows": 3, "maxlength": 500, "data-contador": "500"}),
    )

    def __init__(self, *args, solicitacao: Solicitacao, **kwargs):
        self.solicitacao = solicitacao
        super().__init__(*args, **kwargs)
        # Somente usuários ativos; mantém o responsável atual mesmo se desativado depois.
        qs = Usuario.objects.filter(ativo=True)
        if solicitacao.usuario_responsavel_id:
            qs = Usuario.objects.filter(ativo=True) | Usuario.objects.filter(pk=solicitacao.usuario_responsavel_id)
        self.fields["responsavel"].queryset = qs.order_by("nome")
        self.fields["responsavel"].label_from_instance = lambda u: u.nome

    def clean_observacao(self):
        return sem_html(self.cleaned_data.get("observacao", "").strip())

    def clean(self):
        dados = super().clean()
        if self.errors:
            return dados
        s = self.solicitacao
        resp = dados.get("responsavel")
        mudou = (
            dados["status"] != s.status
            or dados["prioridade"] != s.prioridade
            or (resp.pk if resp else None) != s.usuario_responsavel_id
            or dados.get("observacao")
        )
        if not mudou:
            raise ValidationError("Nenhuma alteração foi informada. Altere um campo ou registre uma observação.")
        return dados


class FiltroForm(forms.Form):
    """Pesquisa e filtros da Tela 3 (RF-03 e RF-04)."""

    q = forms.CharField(required=False, max_length=100)
    categoria = forms.ModelChoiceField(queryset=Categoria.objects.none(), required=False)
    status = forms.ChoiceField(required=False, choices=Solicitacao.Status.choices)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["categoria"].queryset = Categoria.objects.all()
