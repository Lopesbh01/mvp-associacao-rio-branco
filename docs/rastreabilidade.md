# Rastreabilidade: requisitos → telas → código → testes

| Requisito | Tela | Código | Testes |
|---|---|---|---|
| RF-01 Autenticação | Login | `contas/forms.py`, `contas/views.py`, `contas/models.py` | `contas/tests/test_acesso.py` |
| RF-02 Cadastro | Nova Solicitação | `solicitacoes/forms.py::SolicitacaoForm`, `services.registrar_solicitacao`, `views.nova` | `test_cadastro.py` |
| RF-03 Consulta | Consultar / Detalhes | `views.lista`, `views.detalhe` | `test_consulta.py` |
| RF-04 Filtros | Consultar | `forms.FiltroForm`, `views.lista` | `test_consulta.py::test_filtro_*`, `test_pesquisa_*` |
| RF-05 Atualização de status | Atualizar | `forms.AtualizarSolicitacaoForm`, `services.atualizar_solicitacao` | `test_atualizacao.py` |
| RF-06 Histórico automático | Detalhes | `models.Historico`, `services.py` | `test_atualizacao.py`, `test_cadastro.py` |
| RF-07 Responsável | Nova / Atualizar | forms + `services.py` | `test_atualizacao.py::test_responsavel_inativo_*` |
| RF-08 Indicadores | Consultar | `views.lista` (agregação por status) | `test_consulta.py::test_indicadores_*` |
| RNF01 Segurança de acesso | Login | PBKDF2, `throttle.py`, cookies, `login_required` | `test_acesso.py` |
| RNF02 OWASP / proteção de dados | todas | Forms, ORM, escape, `core/middleware.py` (CSP), `.env` | `test_cadastro.py`, `test_acesso.py` |
| RNF03 Desempenho / portabilidade | Consultar | paginação (20), índices, WhiteNoise, `requirements.txt`, `backup_db` | medição abaixo; `apps/core/tests.py` |
| RNF04 Acessibilidade | todas | `templates/_campo.html`, `static/css/app.css` | `test_cadastro.py::test_formulario_tem_rotulos_*`, verificação abaixo |

## Mensagens padronizadas (Experiência 2, item 25)

| Tipo | Texto |
|---|---|
| Sucesso | "Solicitação cadastrada com sucesso!" |
| Erro de preenchimento | "Verifique os campos destacados e corrija as informações." |
| Falha de acesso | "E-mail ou senha inválidos. Verifique os dados e tente novamente." |
| Falha de operação | "Não foi possível concluir a operação. Tente novamente." |

## Verificações executadas no desenvolvimento

* **Desempenho (RNF03):** página de consulta com 105 registros (20 por página), Chromium emulando Pixel 7, 4G simulado
  (5 Mbps ↓ / 1 Mbps ↑ / 150 ms), cache desabilitado, 1 aquecimento + 5 medições → **mediana 0,80 s** (meta ≤ 3 s).
  Refaça no dispositivo real conforme o plano da Experiência 2 e registre a tabela de resultados.
* **Acessibilidade (RNF04):** contrastes calculados (texto ≥ 4,5:1; componentes ≥ 3:1), nenhum controle principal < 44 px,
  sem rolagem horizontal a 200% de ampliação. Complemente com teste de teclado e leitor de tela com usuários.
* **Segurança (RNF02):** `python manage.py check --deploy` sem alertas relevantes (resta apenas o opcional *HSTS preload*).

## Roteiro de validação com o representante (24/11/2026)

O roteiro da Experiência 2 usa o protótipo visual. Com este sistema funcional é possível aplicar as três tarefas **de fato**:
1. localizar *Nova Solicitação*; 2. cadastrar a solicitação fictícia (meta ≤ 180 s); 3. interpretar a listagem e os status.
Use `python manage.py popular_demo` em ambiente de homologação e **não** use dados pessoais reais.
