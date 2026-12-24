# code-smells-project

API de E-commerce em Python/Flask usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
pip install -r requirements.txt
python app.py
```

A aplicação sobe em `http://127.0.0.1:5000`. O banco SQLite (`loja.db`, na raiz do projeto) é criado automaticamente no primeiro boot e, fora de produção, já vem com produtos e usuários de exemplo.

Sem nenhuma variável de ambiente o app roda em modo desenvolvimento: gera uma `SECRET_KEY` aleatória (com aviso no log) e mantém as rotas `/admin/*` bloqueadas.

## Configuração

Todas as opções vêm de variáveis de ambiente, lidas em `config/settings.py`. Veja `.env.example` para a lista completa. O app não carrega `.env` sozinho; exporte as variáveis antes de rodar:

```bash
set -a; . ./.env; set +a
python app.py
```

| Variável | Padrão | Observação |
|---|---|---|
| `APP_ENV` | `development` | `production` exige `SECRET_KEY` e desliga o seed |
| `SECRET_KEY` | aleatória em dev | obrigatória em produção |
| `ADMIN_TOKEN` | vazio | sem ele, `/admin/*` responde 403 |
| `HOST` / `PORT` | `127.0.0.1` / `5000` | |
| `DEBUG` | `false` | nunca ligue com `HOST=0.0.0.0` |
| `DATABASE_PATH` | `loja.db` na raiz | |
| `CORS_ORIGINS` | `*` | lista separada por vírgula para restringir |
| `SEED_DB` | `true` fora de produção | |

## Rotas administrativas

`POST /admin/reset-db` e `POST /admin/query` exigem o header `X-Admin-Token` com o valor de `ADMIN_TOKEN`:

```bash
curl -X POST -H "X-Admin-Token: $ADMIN_TOKEN" http://127.0.0.1:5000/admin/reset-db
```

## Estrutura

```
app.py            composition root (create_app) e entry point
config/           leitura do ambiente
database/         conexão por request, schema e seed
models/           SQL parametrizado e serialização por entidade
services/         regras entre entidades: pedido (transação), relatório (descontos), notificações
controllers/      validação de entrada e fluxo de cada caso de uso (sem Flask)
routes/           blueprints: método + path -> controller, serialização JSON
middlewares/      tratamento central de erros e autorização admin
errors.py         exceções de domínio
security.py       hash de senha (werkzeug)
```

## Senhas

As senhas são gravadas com hash (`werkzeug.security`). Um `loja.db` criado pela versão antiga, com senhas em texto puro, é migrado automaticamente no boot.

## Comportamentos conhecidos (mantidos por contrato)

- Nenhuma rota além de `/admin/*` exige autenticação; o `/login` só valida credenciais e não emite token.
- `PUT /pedidos/<id>/status` responde 200 mesmo para pedido inexistente.
- Cancelar um pedido não devolve o estoque (a notificação apenas registra a intenção).
- Deletar um produto mantém os itens de pedido antigos, exibidos como `"Desconhecido"`.
