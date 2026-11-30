# Modelo de dados

Quatro entidades, conforme a Experiência Prática 2.

```mermaid
erDiagram
    USUARIO ||--o{ SOLICITACAO : "registra (usuario_registro)"
    USUARIO |o--o{ SOLICITACAO : "é responsável (usuario_responsavel)"
    CATEGORIA ||--o{ SOLICITACAO : classifica
    SOLICITACAO ||--o{ HISTORICO : possui
    USUARIO ||--o{ HISTORICO : realiza

    USUARIO { int id_usuario PK
              string nome
              string email UK
              string senha "hash PBKDF2-SHA256"
              string perfil "administrador | colaborador"
              bool ativo }
    CATEGORIA { int id_categoria PK
                string nome UK
                string descricao
                bool ativa }
    SOLICITACAO { int id_solicitacao PK
                  string nome_solicitante
                  string contato_solicitante
                  text descricao "máx. 500"
                  datetime data_registro "automática"
                  string prioridade "baixa | media | alta"
                  string status "aberta | em_andamento | aguardando | concluida"
                  int categoria_id FK
                  int usuario_responsavel_id FK "opcional no modelo"
                  int usuario_registro_id FK }
    HISTORICO { int id_historico PK
                int solicitacao_id FK
                int usuario_id FK
                datetime data_alteracao "automática"
                string acao
                string status_anterior
                string status_novo
                text observacao }
```

## Regras implementadas

* Status inicial **Aberta**; data de registro automática; prioridade e status restritos a valores definidos.
* Exclusão física não faz parte do fluxo: relacionamentos `PROTECT`; usuários e categorias são **desativados**.
* Somente usuários **ativos** e categorias **ativas** podem ser selecionados em novos registros.
* Cada alteração (status, prioridade, responsável ou observação) grava um registro em **Histórico**, na mesma transação.
* Histórico é imutável (edição/exclusão levantam erro; somente leitura no painel administrativo).
* Minimização: sem CPF.

## Decisão de projeto

O formulário **exige** o responsável (campo com `*` no protótipo), embora o modelo o aceite vazio
(RF-07: "atribuição poderá ocorrer posteriormente"); na tela de atualização é possível remover o responsável.
