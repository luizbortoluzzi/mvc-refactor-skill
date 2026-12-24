# ecommerce-api-legacy

LMS API (com fluxo de checkout) em Node.js/Express usada como entrada do desafio `refactor-arch`.

## Como rodar

Requer Node.js >= 20.17.

```bash
npm install
ADMIN_TOKEN=um-token-longo-e-aleatorio npm start
```

A aplicação sobe em `http://127.0.0.1:3000`. O banco SQLite é em memória por padrão e é populado com os dados de demonstração no boot (só quando está vazio).

## Configuração

Todas as variáveis são lidas em `src/config/settings.js`. O app **não** carrega `.env` automaticamente: exporte as variáveis no ambiente do processo. Veja `.env.example`.

| Variável | Padrão | Uso |
|---|---|---|
| `PORT` | `3000` | Porta HTTP |
| `HOST` | `127.0.0.1` | Interface de escuta (use `0.0.0.0` para expor na rede, de forma explícita) |
| `DATABASE_PATH` | `:memory:` | Arquivo SQLite; com um arquivo, os dados persistem entre boots |
| `ADMIN_TOKEN` | — | Token exigido em `X-Admin-Token` pelas rotas administrativas. Sem ele, essas rotas respondem 401 |
| `LOG_LEVEL` | `info` | `debug`, `info`, `warn` ou `error` |

## Endpoints

| Método | Path | Proteção |
|---|---|---|
| POST | `/api/checkout` | pública |
| GET | `/api/admin/financial-report` | `X-Admin-Token` |
| DELETE | `/api/users/:id` | `X-Admin-Token` |

Exemplos de requisições estão em `api.http`.

## Estrutura

```
src/
├── app.js           composition root (monta dependências e sobe o servidor)
├── config/          leitura do ambiente
├── database/        conexão (wrapper async + transações), schema e seed
├── models/          acesso a dados por entidade e relatório financeiro
├── services/        checkout, exclusão de usuário e gateway de pagamento simulado
├── controllers/     validação de entrada e montagem da resposta
├── routes/          mapeamento método + path → controller
├── middlewares/     autorização de admin, tratamento central de erros, asyncHandler
└── lib/             erros de domínio, logger e hash de senha (scrypt)
```
