"""RF-01, RNF01 (autenticação, hash, sessão, limitação) e RNF02 (autorização)."""
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse
from unittest.mock import patch
from django.test import RequestFactory
from apps.contas.forms import LoginForm
from apps.contas import throttle
from apps.contas.views import esqueci_senha

Usuario = get_user_model()
SENHA = "SenhaDemo123!"
MSG = "E-mail ou senha inválidos. Verifique os dados e tente novamente."

ROTAS_PROTEGIDAS = [
    ("core:inicio", {}), ("solicitacoes:lista", {}), ("solicitacoes:nova", {}),
    ("solicitacoes:detalhe", {"pk": 1}), ("solicitacoes:atualizar", {"pk": 1}),
]


class AcessoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.u = Usuario.objects.create_user("ana@assoc.org.br", SENHA, nome="Ana Souza")
        cls.off = Usuario.objects.create_user("off@assoc.org.br", SENHA, nome="Off", ativo=False)

    def setUp(self):
        cache.clear()

    def entrar(self, email, senha):
        return self.client.post(reverse("contas:login"), {"email": email, "senha": senha})

    def test_login_valido_redireciona_ao_menu(self):
        self.assertRedirects(self.entrar("ana@assoc.org.br", SENHA), reverse("core:inicio"))
        self.assertContains(self.client.get(reverse("core:inicio")), "Bem-vindo ao Sistema de Solicitações da Associação!")

    def test_email_nao_diferencia_maiusculas(self):
        self.assertRedirects(self.entrar("ANA@Assoc.org.br", SENHA), reverse("core:inicio"))

    def test_senha_incorreta_usuario_inativo_e_inexistente_recebem_mesma_mensagem(self):
        for email, senha in [("ana@assoc.org.br", "errada"), ("off@assoc.org.br", SENHA), ("naoexiste@x.com", SENHA)]:
            self.client.logout()
            resp = self.entrar(email, senha)
            self.assertEqual(resp.status_code, 200)
            self.assertContains(resp, MSG)
            self.assertNotIn("_auth_user_id", self.client.session)

    def test_rotas_internas_exigem_autenticacao(self):
        for nome, kw in ROTAS_PROTEGIDAS:
            url = reverse(nome, kwargs=kw)
            resp = self.client.get(url)
            self.assertRedirects(resp, f"{reverse('contas:login')}?next={url}", fetch_redirect_response=False)

    def test_post_sem_login_nao_cria_nada(self):
        resp = self.client.post(reverse("solicitacoes:nova"), {"nome_solicitante": "x"})
        self.assertEqual(resp.status_code, 302)

    def test_logout_invalida_a_sessao(self):
        self.entrar("ana@assoc.org.br", SENHA)
        self.assertEqual(self.client.get(reverse("contas:logout")).status_code, 405)  # só POST
        self.client.post(reverse("contas:logout"))
        resp = self.client.get(reverse("solicitacoes:lista"))
        self.assertEqual(resp.status_code, 302)

    @override_settings(LOGIN_MAX_TENTATIVAS=3)
    def test_limitacao_de_tentativas_repetidas(self):
        for _ in range(3):
            self.entrar("ana@assoc.org.br", "errada")
        resp = self.entrar("ana@assoc.org.br", SENHA)  # mesmo com a senha certa
        self.assertContains(resp, "Muitas tentativas de acesso")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_senha_armazenada_com_pbkdf2_sha256_e_nunca_em_texto(self):
        self.assertTrue(self.u.password.startswith("pbkdf2_sha256$"))
        self.assertNotIn(SENHA, self.u.password)
        self.assertEqual(settings.PASSWORD_HASHERS, ["django.contrib.auth.hashers.PBKDF2PasswordHasher"])

    def test_redirecionamento_externo_via_next_e_ignorado(self):
        resp = self.client.post(reverse("contas:login") + "?next=https://malicioso.example/",
                                {"email": "ana@assoc.org.br", "senha": SENHA})
        self.assertRedirects(resp, reverse("core:inicio"))

    def test_cabecalhos_de_seguranca_e_csp(self):
        resp = self.client.get(reverse("contas:login"))
        csp = resp.headers["Content-Security-Policy"]
        self.assertIn("script-src 'self'", csp)
        self.assertNotIn("unsafe-inline", csp)
        self.assertEqual(resp.headers["X-Frame-Options"], "DENY")
        self.assertEqual(resp.headers["X-Content-Type-Options"], "nosniff")

    def test_paginas_internas_nao_ficam_em_cache(self):
        self.entrar("ana@assoc.org.br", SENHA)
        self.assertIn("no-store", self.client.get(reverse("solicitacoes:lista")).headers["Cache-Control"])

    def test_erro_404_e_generico(self):
        resp = self.client.get("/rota-inexistente/")
        self.assertEqual(resp.status_code, 404)

    def test_cookies_de_sessao_httponly(self):
        resp = self.entrar("ana@assoc.org.br", SENHA)
        self.assertTrue(resp.cookies["sessionid"]["httponly"])
        self.assertEqual(resp.cookies["sessionid"]["samesite"], "Lax")

    def test_apenas_administrador_acessa_o_painel_de_gestao(self):
        adm = Usuario.objects.create_user("adm@x.org", SENHA, nome="Adm", perfil="administrador")
        self.assertFalse(self.u.is_staff)
        self.assertTrue(adm.is_staff)
        self.client.force_login(self.u)
        self.assertEqual(self.client.get("/" + settings.ADMIN_URL).status_code, 302)

    def test_login_sem_email_ou_senha_nao_tenta_autenticar(self):
        request = RequestFactory().post("/login/")

        with patch("apps.contas.forms.authenticate") as autenticacao:
            formulario_sem_email = LoginForm(
                data={"email": "", "senha": SENHA},
                request=request,
            )

            self.assertFalse(formulario_sem_email.is_valid())
            autenticacao.assert_not_called()
            formulario_sem_senha = LoginForm(
                data={"email": "ana@assoc.org.br", "senha": ""},
                request=request,
            )

            self.assertFalse(formulario_sem_senha.is_valid())
            autenticacao.assert_not_called()

    def test_criacao_usuario_sem_email_rejeita_operacao(self):
        with self.assertRaisesRegex(ValueError, "obrigat"):
            Usuario.objects.create_user("", SENHA, nome="Sem E-mail")

    def test_representacao_textual_usuario_retorna_nome(self):
        self.assertEqual(str(self.u), "Ana Souza")

    @override_settings(LOGIN_BLOQUEIO_SEGUNDOS=60)
    def test_registrar_falha_recria_contador_quando_chave_expira(self):
        request = RequestFactory().post(
            "/login/",
            REMOTE_ADDR="192.0.2.1",
        )
        email = "ana@assoc.org.br"

        with patch("apps.contas.throttle.cache.add") as cache_add:
            with patch(
                "apps.contas.throttle.cache.incr",
                side_effect=ValueError,
            ):
                with patch("apps.contas.throttle.cache.set") as cache_set:
                    throttle.registrar_falha(request, email)

        chave = throttle._chave(request, email)

        cache_add.assert_called_once_with(chave, 0, 60)
        cache_set.assert_called_once_with(chave, 1, 60)

    def test_usuario_autenticado_ao_acessar_login_e_redirecionado(self):
        self.client.force_login(self.u)

        resp = self.client.get(reverse("contas:login"))

        self.assertRedirects(resp, reverse("core:inicio"))

    def test_login_valido_aceita_destino_interno_em_next(self):
        destino = reverse("solicitacoes:lista")

        resp = self.client.post(
            reverse("contas:login"),
            {
                "email": "ana@assoc.org.br",
                "senha": SENHA,
                "next": destino,
            },
        )

        self.assertRedirects(resp, destino)

    def test_pagina_esqueci_senha_exibe_orientacao(self):
        request = RequestFactory().get("/esqueci-senha/")

        resp = esqueci_senha(request)

        self.assertEqual(resp.status_code, 200)
        self.assertIn(
            "Procure o coordenador pessoalmente",
            resp.content.decode("utf-8"),
        )
