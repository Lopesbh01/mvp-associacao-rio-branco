from django import forms
from django.contrib.auth import authenticate

from . import throttle

MSG_CREDENCIAIS = "E-mail ou senha inválidos. Verifique os dados e tente novamente."
MSG_BLOQUEIO = "Muitas tentativas de acesso. Aguarde alguns minutos e tente novamente."


class LoginForm(forms.Form):
    email = forms.EmailField(
        label="E-mail",
        max_length=254,
        widget=forms.EmailInput(attrs={"autocomplete": "username", "autofocus": True}),
    )
    senha = forms.CharField(
        label="Senha",
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
        strip=False,
    )

    def __init__(self, *args, request=None, **kwargs):
        self.request = request
        self.usuario = None
        super().__init__(*args, **kwargs)

    def clean(self):
        dados = super().clean()
        email, senha = dados.get("email"), dados.get("senha")
        if not email or not senha:
            return dados
        if throttle.bloqueado(self.request, email):
            raise forms.ValidationError(MSG_BLOQUEIO, code="bloqueado")
        usuario = authenticate(self.request, username=email.strip().lower(), password=senha)
        if usuario is None:
            throttle.registrar_falha(self.request, email)
            # Mensagem genérica: não revela se o e-mail existe.
            raise forms.ValidationError(MSG_CREDENCIAIS, code="invalido")
        throttle.limpar(self.request, email)
        self.usuario = usuario
        return dados
