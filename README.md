# Sistema de Solicitações — Associação Comunitária do Bairro Rio Branco

MVP de uma **aplicação web responsiva** para registrar, organizar e acompanhar as solicitações dos moradores,
substituindo mensagens dispersas, anotações e planilhas por um único ambiente com histórico e responsável por demanda.

> Projeto de Software — Experiências Práticas 1 e 2 · Análise e Desenvolvimento de Sistemas
> **ODS 16 — Meta 16.6:** instituições eficazes, responsáveis e transparentes.

| Item | Decisão (conforme a Experiência Prática 2) |
|---|---|
| Arquitetura | Monolítica em camadas, organizada em MVC (no Django: Model · View/Controller · Template) |
| Linguagem / framework | Python 3.12 · Django 5.2 LTS |
| Banco de dados | SQLite (migração futura para PostgreSQL via ORM) |
| Interface | Bootstrap 5.3 (servido localmente, sem CDN) · responsiva · acessível |
| Autenticação | E-mail + senha, hash **PBKDF2-HMAC-SHA256** com salt individual, sessão com cookies protegidos |
| Testes | Django `TestCase` (42 testes) |

## Funcionalidades (requisitos do MVP)

| Requisito | Prioridade | Onde está |
|---|---|---|
| RF-01 Autenticação por e-mail e senha | Obrigatório | `apps/contas` |
| RF-02 Cadastro de solicitação (status inicial *Aberta*, data automática) | Obrigatório | `apps/solicitacoes` · tela **Nova Solicitação** |
| RF-03 Consulta e detalhes | Obrigatório | tela **Consultar Solicitações** |
| RF-04 Pesquisa e filtros por categoria e status | Obrigatório | idem |
| RF-05 Atualização de status (*Aberta, Em andamento, Aguardando, Concluída*) | Obrigatório | tela **Atualizar** |
| RF-06 Histórico automático de cada alteração (quem, quando, de/para) | Obrigatório | `services.py` + tela de detalhes |
| RF-07 Atribuição de responsável (somente usuários ativos) | Obrigatório | formulários |
| RF-08 Painel de indicadores (Total, Abertas, Em andamento, Aguardando, Concluídas) | Desejável | topo da listagem |

**Fora do escopo desta versão:** app nativo, integração com WhatsApp/SMS, relatórios avançados / BI.

Detalhes da rastreabilidade requisito → código → teste em [`docs/rastreabilidade.md`](docs/rastreabilidade.md).

## Rodando localmente

Requisitos: **Python 3.12+** (Windows 10+, Linux ou macOS).

```bash
git clone <URL-DO-SEU-REPOSITORIO>
cd <pasta-do-repositorio>

python -m venv .venv
# Windows:  .venv\Scripts\activate        Linux/macOS:  source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env          # Windows: copy .env.example .env  (edite SECRET_KEY)
python manage.py migrate      # cria o banco e as categorias iniciais
python manage.py createsuperuser   # primeiro Administrador (e-mail, nome e senha)
python manage.py runserver
```

Acesse <http://127.0.0.1:8000/> e entre com o usuário criado.

### Dados fictícios para demonstração (somente desenvolvimento)

```bash
python manage.py popular_demo              # 5 registros iguais ao protótipo
python manage.py popular_demo --volume 100 # base de 100 solicitações (teste de desempenho)
```

Login de demonstração: `colaborador@associacao.org.br` / `SenhaDemo123!`.
O comando **se recusa a rodar com `DEBUG=False`** para não criar usuários com senha pública em produção.

### Gestão de usuários e categorias

Usuários *Administrador* acessam o painel em `/gestao/` (caminho configurável em `ADMIN_URL`) para
cadastrar/desativar colaboradores, redefinir senhas e gerenciar categorias.
Usuários e categorias são **desativados, nunca excluídos**, para preservar o histórico. Solicitações e histórico são somente leitura no painel
(alterações passam pelo sistema, que registra o histórico).

> A tela *Esqueci minha senha* orienta procurar o Administrador: o envio de e-mail não faz parte do MVP.

## Configuração (variáveis de ambiente)

Veja [`.env.example`](.env.example). Nada sensível fica no código.

| Variável | Função |
|---|---|
| `SECRET_KEY` | Obrigatória quando `DEBUG=False` |
| `DEBUG` | `False` em produção (padrão: `False`) |
| `ALLOWED_HOSTS` | Hosts permitidos, separados por vírgula |
| `CSRF_TRUSTED_ORIGINS` | Origens `https://...` confiáveis |
| `DATABASE_PATH` | Caminho do SQLite (use diretório **persistente** em produção) |
| `SECURE_SSL` | `True` ativa HTTPS obrigatório, cookies `Secure` e HSTS (padrão: ligado quando `DEBUG=False`) |
| `ADMIN_URL` | Caminho do painel administrativo |
| `LOGIN_MAX_TENTATIVAS` / `LOGIN_BLOQUEIO_SEGUNDOS` | Limitação de tentativas de login (5 / 300 s) |

## Testes

```bash
python manage.py test
```

Cobrem: cadastro e validações no servidor, rejeição de HTML/script, exibição escapada (XSS), SQL injection tratado como texto,
consulta, filtros, paginação de 20 itens, indicadores, atualização de status com histórico, imutabilidade do histórico,
atomicidade (falha no histórico desfaz o cadastro), login/logout, limitação de tentativas, hash PBKDF2, bloqueio de rotas sem login,
redirecionamento externo via `next`, cabeçalhos de segurança/CSP e backup.

O workflow [`.github/workflows/ci.yml`](.github/workflows/ci.yml) roda checagens, testes e `pip-audit` a cada *push*.

## Implantação (RNF03)

O sistema roda em qualquer servidor Linux com Python. A hospedagem precisa oferecer **HTTPS e armazenamento persistente**
(não use plano gratuito que apague o disco a cada reinício, pois o SQLite é um arquivo). Confirme limites de memória, tráfego e suspensão por inatividade antes de escolher o provedor.

```bash
pip install -r requirements.txt
export SECRET_KEY='<chave longa e aleatória>'
export DEBUG=False
export ALLOWED_HOSTS='sistema.exemplo.org'
export CSRF_TRUSTED_ORIGINS='https://sistema.exemplo.org'
export DATABASE_PATH=/var/dados/db.sqlite3          # diretório persistente

python manage.py migrate
python manage.py createsuperuser
python manage.py collectstatic --noinput
gunicorn config.wsgi --bind 0.0.0.0:8000 --workers 2   # atrás do proxy HTTPS do provedor
```

Arquivos estáticos são servidos pelo WhiteNoise. Em produção valide com `python manage.py check --deploy`.
Gere a chave com: `python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"`.

### Backup e restauração

```bash
python manage.py backup_db --destino /caminho/protegido --manter 30   # agende no cron
```

Para restaurar: pare a aplicação, substitua o arquivo indicado em `DATABASE_PATH` pela cópia e reinicie.
Guarde as cópias em local separado, com acesso restrito (contêm dados pessoais).

### Quando migrar para PostgreSQL

Se houver muitos acessos simultâneos de escrita, troque `DATABASES` em `config/settings.py` por PostgreSQL;
os modelos e consultas usam apenas o ORM.

## Segurança e privacidade (RNF01 e RNF02)

* Senhas só em hash PBKDF2-SHA256; mensagens de erro de login genéricas; limitação temporária de tentativas; sessão invalidada no logout.
* Autenticação e autorização verificadas **no servidor** em todas as rotas internas; páginas internas sem cache.
* Validação no servidor (Django Forms); ORM com consultas parametrizadas; escape automático de saída; HTML rejeitado nos campos de texto.
* **CSP estrita** (`script-src 'self'`, sem `unsafe-inline`), `X-Frame-Options: DENY`, `nosniff`, cookies `HttpOnly`/`SameSite`.
* Segredos em variáveis de ambiente; erros genéricos ao usuário e detalhes técnicos apenas no log.
* **Minimização (LGPD):** coleta apenas nome, contato e descrição. CPF não é coletado.
* Nunca versione `.env` nem o arquivo do banco (já estão no `.gitignore`).

## Acessibilidade (RNF04)

Contraste ≥ 4,5:1 em textos e ≥ 3:1 em componentes; alvos de toque ≥ 44 × 44 px; rótulos associados a todos os campos;
erros junto ao campo (`aria-invalid` / `aria-describedby`) e sem depender só da cor; status por **texto + símbolo + cor**;
navegação por teclado com foco visível e link "Ir para o conteúdo"; ampliação a 200% sem rolagem horizontal; menu recolhível em telas pequenas.

## Estrutura

```
config/                 configurações, rotas, WSGI
apps/
  contas/               Usuário (e-mail, perfil, ativo), login/logout, limitação de tentativas
  solicitacoes/         Categoria, Solicitação, Histórico · services.py (regras) · forms · views
  core/                 menu inicial, CSP e cabeçalhos, páginas de erro, backup_db
templates/  static/     View (Bootstrap 5.3 local, CSS e JS próprios)
docs/                   modelo de dados e rastreabilidade
```

Mapeamento MVC: **Model** = `models.py` + `services.py` · **Controller** = `views.py`/`forms.py` · **View** = `templates/`.
