"""Entidade Usuário (colaboradores autorizados a acessar o sistema)."""
from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models


class UsuarioManager(BaseUserManager):
    use_in_migrations = True

    def _criar(self, email, password, **extra):
        if not email:
            raise ValueError("O e-mail é obrigatório.")
        email = self.normalize_email(email).lower()
        usuario = self.model(email=email, **extra)
        usuario.set_password(password)  # hash PBKDF2-SHA256 com salt individual
        usuario.save(using=self._db)
        return usuario

    def create_user(self, email, password=None, **extra):
        extra.setdefault("perfil", Usuario.Perfil.COLABORADOR)
        return self._criar(email, password, **extra)

    def create_superuser(self, email, password=None, **extra):
        extra.setdefault("perfil", Usuario.Perfil.ADMINISTRADOR)
        extra["is_superuser"] = True
        return self._criar(email, password, **extra)


class Usuario(AbstractBaseUser, PermissionsMixin):
    """Colaborador da associação. Autenticação por e-mail e senha (RF-01)."""

    class Perfil(models.TextChoices):
        ADMINISTRADOR = "administrador", "Administrador"
        COLABORADOR = "colaborador", "Colaborador"

    nome = models.CharField("Nome", max_length=150)
    email = models.EmailField("E-mail", unique=True)
    perfil = models.CharField(
        "Perfil", max_length=15, choices=Perfil.choices, default=Perfil.COLABORADOR
    )
    ativo = models.BooleanField("Ativo", default=True)

    objects = UsuarioManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["nome"]

    class Meta:
        verbose_name = "Usuário"
        verbose_name_plural = "Usuários"
        ordering = ["nome"]

    def __str__(self):
        return self.nome

    # Somente usuários ativos podem acessar o sistema (RF-01).
    @property
    def is_active(self):
        return self.ativo

    # Administradores acessam o painel de gestão (usuários e categorias).
    @property
    def is_staff(self):
        return self.ativo and (
            self.perfil == self.Perfil.ADMINISTRADOR or self.is_superuser
        )

    @property
    def primeiro_nome(self):
        return self.nome.split()[0] if self.nome else "Colaborador"

    def save(self, *args, **kwargs):
        self.email = (self.email or "").strip().lower()
        super().save(*args, **kwargs)
