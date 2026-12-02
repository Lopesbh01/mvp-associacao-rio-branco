
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.test import RequestFactory, TestCase

from apps.contas.admin import UsuarioCriacaoForm

Usuario = get_user_model()


class UsuarioAdminCoberturaTests(TestCase):

    def setUp(self):
        self.factory = RequestFactory()
        self.admin_model = admin.site._registry[Usuario]

        self.administrador = Usuario.objects.create_user(
            "admin.cobertura@teste.org",
            "SenhaDemo123!",
            nome="Administrador",
            perfil=Usuario.Perfil.ADMINISTRADOR,
        )

        self.colaborador = Usuario.objects.create_user(
            "colaborador.cobertura@teste.org",
            "SenhaDemo123!",
            nome="Colaborador",
        )

        self.superusuario = Usuario.objects.create_superuser(
            "super.cobertura@teste.org",
            "SenhaDemo123!",
            nome="Superusuario",
        )

        self.request = self.factory.get("/admin/")
        self.request.user = self.administrador

    def test_administrador_inativo_nao_acessa_modulo(self):
        self.administrador.ativo = False

        self.assertFalse(
            self.admin_model.has_module_permission(self.request)
        )

        self.assertFalse(
            self.admin_model.has_add_permission(self.request)
        )

    def test_colaborador_nao_acessa_modulo_administrativo(self):
        self.request.user = self.colaborador

        self.assertFalse(
            self.admin_model.has_module_permission(self.request)
        )

    def test_superusuario_visualiza_todos_os_usuarios(self):
        self.request.user = self.superusuario

        queryset = self.admin_model.get_queryset(self.request)

        self.assertIn(self.administrador, queryset)
        self.assertIn(self.colaborador, queryset)
        self.assertIn(self.superusuario, queryset)

    def test_superusuario_recebe_todos_os_fieldsets(self):
        self.request.user = self.superusuario

        fieldsets = self.admin_model.get_fieldsets(
            self.request,
            self.colaborador,
        )

        self.assertEqual(fieldsets, self.admin_model.fieldsets)

    def test_administrador_comum_recebe_fieldsets_restritos(self):
        fieldsets = self.admin_model.get_fieldsets(
            self.request,
            self.colaborador,
        )

        self.assertEqual(
            fieldsets,
            (
                (None, {"fields": ("email", "password")}),
                ("Dados", {"fields": ("nome", "ativo")}),
            ),
        )

    def test_criacao_utiliza_formulario_especifico(self):
        formulario = self.admin_model.get_form(self.request)

        self.assertTrue(
            issubclass(formulario, UsuarioCriacaoForm)
        )

        self.assertIn("senha", formulario.base_fields)

    def test_administrador_comum_so_pode_selecionar_perfil_colaborador(self):
        campo = Usuario._meta.get_field("perfil")

        formulario = self.admin_model.formfield_for_choice_field(
            campo,
            self.request,
        )

        valores = [
            valor
            for valor, rotulo in formulario.choices
            if valor
        ]

        self.assertEqual(
            valores,
            [Usuario.Perfil.COLABORADOR],
        )

    def test_superusuario_visualiza_todos_os_perfis(self):
        self.request.user = self.superusuario

        campo = Usuario._meta.get_field("perfil")

        formulario = self.admin_model.formfield_for_choice_field(
            campo,
            self.request,
        )

        valores = [
            valor
            for valor, rotulo in formulario.choices
            if valor
        ]

        self.assertIn(Usuario.Perfil.ADMINISTRADOR, valores)
        self.assertIn(Usuario.Perfil.COLABORADOR, valores)

    def test_superusuario_pode_visualizar_e_alterar_colaborador(self):
        self.request.user = self.superusuario

        self.assertTrue(
            self.admin_model.has_view_permission(
                self.request,
                self.colaborador,
            )
        )

        self.assertTrue(
            self.admin_model.has_change_permission(
                self.request,
                self.colaborador,
            )
        )

    def test_superusuario_pode_salvar_usuario_administrador(self):
        novo_usuario = Usuario(
            nome="Novo Administrador",
            email="novo.admin@teste.org",
            perfil=Usuario.Perfil.ADMINISTRADOR,
            is_superuser=True,
        )

        self.request.user = self.superusuario

        self.admin_model.save_model(
            self.request,
            novo_usuario,
            None,
            False,
        )

        novo_usuario.refresh_from_db()

        self.assertEqual(
            novo_usuario.perfil,
            Usuario.Perfil.ADMINISTRADOR,
        )

        self.assertTrue(novo_usuario.is_superuser)

    def test_superusuario_tambem_nao_pode_excluir_usuarios(self):
        self.request.user = self.superusuario

        self.assertFalse(
            self.admin_model.has_delete_permission(self.request)
        )

    def test_formulario_aceita_senha_forte(self):
        form = UsuarioCriacaoForm(data={
            "nome": "Pessoa de Teste",
            "email": "pessoa.nova@exemplo.org",
            "perfil": Usuario.Perfil.COLABORADOR,
            "ativo": True,
            "senha": "T3st-Unique-Password-2026!xQ",
        })

        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(
            form.cleaned_data["senha"],
            "T3st-Unique-Password-2026!xQ",
        )

    def test_get_fieldsets_retorna_campos_de_criacao(self):
        fieldsets = self.admin_model.get_fieldsets(self.request)

        self.assertEqual(
            fieldsets,
            self.admin_model.add_fieldsets,
        )

    def test_administrador_inativo_nao_pode_visualizar_ou_alterar(self):
        self.administrador.ativo = False

        self.assertFalse(
            self.admin_model.has_view_permission(self.request)
        )

        self.assertFalse(
            self.admin_model.has_change_permission(self.request)
        )
