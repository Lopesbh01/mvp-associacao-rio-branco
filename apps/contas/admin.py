from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.password_validation import validate_password

from .models import Usuario


class UsuarioCriacaoForm(forms.ModelForm):
    senha = forms.CharField(label="Senha", widget=forms.PasswordInput, strip=False)

    class Meta:
        model = Usuario
        fields = ("nome", "email", "perfil", "ativo")

    def clean_senha(self):
        senha = self.cleaned_data["senha"]

        usuario = self.instance
        usuario.nome = self.cleaned_data.get("nome", "")
        usuario.email = self.cleaned_data.get("email", "")

        validate_password(senha, user=usuario)
        return senha


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    """Administração de usuários com restrição de privilégios."""

    add_form = UsuarioCriacaoForm
    list_display = ("nome", "email", "perfil", "ativo")
    list_filter = ("perfil", "ativo")
    search_fields = ("nome", "email")
    ordering = ("nome",)

    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Dados", {"fields": ("nome", "perfil", "ativo")}),
        ("Permissões", {"fields": ("is_superuser", "groups", "user_permissions")}),
    )

    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("nome", "email", "senha", "perfil", "ativo"),
        }),
    )

    def _administrador_operacional(self, request):
        return (
            request.user.is_active
            and request.user.is_staff
            and (
                request.user.is_superuser
                or request.user.perfil == Usuario.Perfil.ADMINISTRADOR
            )
        )

    def has_module_permission(self, request):
        return self._administrador_operacional(request)

    def get_queryset(self, request):
        queryset = super().get_queryset(request)

        if not request.user.is_superuser:
            queryset = queryset.filter(
                perfil=Usuario.Perfil.COLABORADOR,
                is_superuser=False,
            )

        return queryset

    def get_fieldsets(self, request, obj=None):
        if obj is None:
            return self.add_fieldsets

        if request.user.is_superuser:
            return self.fieldsets

        return (
            (None, {"fields": ("email", "password")}),
            ("Dados", {"fields": ("nome", "ativo")}),
        )

    def get_form(self, request, obj=None, **kwargs):
        if obj is None:
            kwargs["form"] = self.add_form
            kwargs["fields"] = (
                "nome", "email", "senha", "perfil", "ativo"
            )

        return super(UserAdmin, self).get_form(request, obj, **kwargs)

    def formfield_for_choice_field(self, db_field, request, **kwargs):
        if (
            db_field.name == "perfil"
            and not request.user.is_superuser
        ):
            kwargs["choices"] = (
                (Usuario.Perfil.COLABORADOR, "Colaborador"),
            )

        return super().formfield_for_choice_field(
            db_field, request, **kwargs
        )

    def has_view_permission(self, request, obj=None):
        if not self._administrador_operacional(request):
            return False

        if obj is not None and not request.user.is_superuser:
            return (
                obj.perfil == Usuario.Perfil.COLABORADOR
                and not obj.is_superuser
            )

        return True

    def has_add_permission(self, request):
        return self._administrador_operacional(request)

    def has_change_permission(self, request, obj=None):
        if not self._administrador_operacional(request):
            return False

        if obj is not None and not request.user.is_superuser:
            return (
                obj.perfil == Usuario.Perfil.COLABORADOR
                and not obj.is_superuser
            )

        return True

    def save_model(self, request, obj, form, change):
        if not request.user.is_superuser:
            if change:
                original = self.model.objects.get(pk=obj.pk)
                obj.perfil = original.perfil
                obj.is_superuser = original.is_superuser
            else:
                obj.perfil = Usuario.Perfil.COLABORADOR
                obj.is_superuser = False

        super().save_model(request, obj, form, change)

    def has_delete_permission(self, request, obj=None):
        # Usuários são desativados, nunca excluídos pelo painel.
        return False