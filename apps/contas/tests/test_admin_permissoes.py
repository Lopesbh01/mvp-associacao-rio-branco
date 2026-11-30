from apps.contas.admin import UsuarioCriacaoForm
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import ReadOnlyPasswordHashField
from django.test import RequestFactory, TestCase

Usuario = get_user_model()


class AdminPermissoesTests(TestCase):

    def setUp(self):
        self.factory = RequestFactory()
        self.admin_model = admin.site._registry[Usuario]

        self.administrador = Usuario.objects.create_user(
            "admin@teste.org",
            "SenhaDemo123!",
            nome="Administrador",
            perfil=Usuario.Perfil.ADMINISTRADOR,
        )

        self.colaborador = Usuario.objects.create_user(
            "colaborador@teste.org",
            "SenhaDemo123!",
            nome="Colaborador",
        )

        self.request = self.factory.get("/gestao/")
        self.request.user = self.administrador

    def test_administrador_comum_pode_acessar_gestao_de_usuarios(self):
        self.assertTrue(
            self.admin_model.has_module_permission(self.request)
        )
        self.assertTrue(
            self.admin_model.has_add_permission(self.request)
        )

    def test_administrador_comum_nao_visualiza_outros_administradores(self):
        queryset = self.admin_model.get_queryset(self.request)

        self.assertIn(self.colaborador, queryset)
        self.assertNotIn(self.administrador, queryset)

    def test_administrador_nao_pode_promover_colaborador(self):
        self.colaborador.perfil = Usuario.Perfil.ADMINISTRADOR
        self.colaborador.is_superuser = True

        self.admin_model.save_model(
            self.request,
            self.colaborador,
            None,
            True,
        )

        self.colaborador.refresh_from_db()

        self.assertEqual(
            self.colaborador.perfil,
            Usuario.Perfil.COLABORADOR,
        )
        self.assertFalse(self.colaborador.is_superuser)

    def test_administrador_nao_pode_criar_superusuario(self):
        novo_usuario = Usuario(
            nome="Novo Colaborador",
            email="novo@teste.org",
            perfil=Usuario.Perfil.ADMINISTRADOR,
            is_superuser=True,
        )

        self.admin_model.save_model(
            self.request,
            novo_usuario,
            None,
            False,
        )

        novo_usuario.refresh_from_db()

        self.assertEqual(
            novo_usuario.perfil,
            Usuario.Perfil.COLABORADOR,
        )
        self.assertFalse(novo_usuario.is_superuser)

    def test_administrador_comum_nao_pode_excluir_usuarios(self):
        self.assertFalse(
            self.admin_model.has_delete_permission(self.request)
        )
    
    def test_formulario_rejeita_senha_semelhante_ao_nome(self):
        nome = "NomePersonalizadoParaTeste"

        form = UsuarioCriacaoForm(data={
            "nome": nome,
            "email": "pessoa@exemplo.org",
            "perfil": Usuario.Perfil.COLABORADOR,
            "ativo": True,
            "senha": nome + "123!",
        })

        self.assertFalse(form.is_valid())
        self.assertIn("senha", form.errors)

    def test_formulario_rejeita_senha_semelhante_ao_email(self):
        email = "identificador.unico.para.teste@exemplo.org"

        form = UsuarioCriacaoForm(data={
            "nome": "Pessoa Semelhante",
            "email": email,
            "perfil": Usuario.Perfil.COLABORADOR,
            "ativo": True,
            "senha": "identificador.unico.para.teste123!",
        })

        self.assertFalse(form.is_valid())
        self.assertIn("senha", form.errors)

    def test_edicao_utiliza_campo_de_senha_somente_leitura(self):
        formulario_edicao = self.admin_model.get_form(
            self.request,
            self.colaborador,
        )

        formulario = formulario_edicao(instance=self.colaborador)

        self.assertIsInstance(
            formulario.fields["password"],
            ReadOnlyPasswordHashField,
        )

    def test_edicao_preserva_senha_atual_do_colaborador(self):
        senha_original = self.colaborador.password

        self.colaborador.nome = "Colaborador Atualizado"

        self.admin_model.save_model(
            self.request,
            self.colaborador,
            None,
            True,
        )

        self.colaborador.refresh_from_db()

        self.assertEqual(
            self.colaborador.password,
            senha_original,
        )

        self.assertTrue(
            self.colaborador.check_password("SenhaDemo123!")
        )    

    def test_administrador_comum_nao_pode_visualizar_outro_administrador(self):
        self.assertFalse(
            self.admin_model.has_view_permission(
                self.request,
                self.administrador,
            )
        )

    def test_administrador_comum_nao_pode_alterar_outro_administrador(self):
        self.assertFalse(
            self.admin_model.has_change_permission(
                self.request,
                self.administrador,
            )
        )