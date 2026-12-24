# task-manager-api

API de Task Manager em Python/Flask (tasks, usuários, categorias e relatórios), organizada em camadas MVC.

## Como rodar

```bash
pip install -r requirements.txt
cp .env.example .env   # opcional: ajuste as variáveis
python seed.py
python app.py
```

A aplicação sobe em `http://127.0.0.1:5000`. O `seed.py` apaga e popula o banco SQLite (`instance/tasks.db`) com usuários, categorias e tasks de exemplo — **rode-o antes do primeiro boot**, caso contrário os endpoints vão retornar listas vazias.

## Configuração

Todas as variáveis são lidas em `config/settings.py`; o arquivo `.env` na raiz do projeto é carregado automaticamente se existir. Veja `.env.example`.

| Variável | Padrão | Descrição |
|---|---|---|
| `APP_ENV` | `development` | Com `production`, o boot falha se `SECRET_KEY` não estiver definida |
| `SECRET_KEY` | aleatória (dev) | Assina os tokens de login. Em dev, sem valor, é gerada a cada boot (com aviso) |
| `FLASK_DEBUG` | `false` | Liga o modo debug. Nunca use com `HOST=0.0.0.0` |
| `HOST` / `PORT` | `127.0.0.1` / `5000` | Endereço do servidor de desenvolvimento |
| `DATABASE_URL` | `sqlite:///tasks.db` | URI do SQLAlchemy |
| `CORS_ORIGINS` | `*` | `*` ou lista separada por vírgula |

## Estrutura

```
app.py              composition root (create_app) e `python app.py`
config/settings.py  leitura do ambiente
database.py         instância do SQLAlchemy e commit transacional
exceptions.py       exceções de domínio (sem HTTP)
models/             entidades, regras da entidade e consultas
controllers/        validação e fluxo de cada caso de uso
services/           emissão de token assinado
routes/             blueprints: método + path → controller, serialização JSON
middlewares/        tradução de exceções em respostas {"error": ...}
seed.py             dados de desenvolvimento
```

## Observações

- `POST /login` devolve um token assinado no campo `token`, mas nenhum endpoint exige autenticação ainda.
- Senhas são gravadas com hash forte (Werkzeug). Hashes MD5 de bancos antigos continuam aceitos e são regravados no primeiro login.
