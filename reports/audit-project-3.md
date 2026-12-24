================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0 (Flask-SQLAlchemy 3.1.1)
Files:   12 analyzed | ~1155 lines of code
Date:    2026-12-23

## Summary
CRITICAL: 3 | HIGH: 5 | MEDIUM: 6 | LOW: 4

## Findings

### [CRITICAL] Exposição de dados sensíveis (AP-04)
File: models/user.py:16-25; routes/user_routes.py:33, 85, 129, 209
Description: `User.to_dict()` inclui `'password': self.password` (models/user.py:21). Esse dicionário é devolvido em `GET /users/<id>` (`get_user`, user_routes.py:33), `POST /users` (`create_user`, :85), `PUT /users/<id>` (`update_user`, :129) e no campo `user` de `POST /login` (`login`, :209).
Impact: qualquer cliente obtém o hash MD5 da senha de qualquer usuário só pelo id; combinado com AP-06, as senhas fracas do seed (`'1234'`, `'abcd'`) são quebradas por tabela pronta em segundos.
Recommendation: remover `password` da serialização (mantendo os demais campos); serialização sem segredos (PB de serialização do playbook).

### [CRITICAL] Senha com hash fraco (AP-06)
File: models/user.py:27-32
Description: `set_password` grava `hashlib.md5(pwd.encode()).hexdigest()` e `check_password` compara com o mesmo MD5, sem salt nem custo.
Impact: hashes idênticos para senhas idênticas e força bruta trivial; com o vazamento de AP-04, o banco inteiro de credenciais fica comprometido.
Recommendation: `werkzeug.security.generate_password_hash`/`check_password_hash` (scrypt/pbkdf2 com salt). Hashes MD5 legados continuam aceitos no login e são regravados no novo formato.

### [CRITICAL] Credenciais hardcoded (AP-03)
File: app.py:13; services/notification_service.py:7-10
Description: `app.config['SECRET_KEY'] = 'super-se...'` fixo no entry point; `NotificationService.__init__` define `email_user = 'taskmanager@...'` e `email_password = 'senh...'` literais.
Impact: o segredo de sessão/assinatura e a senha SMTP ficam no repositório; qualquer token assinado com essa chave pode ser forjado por quem leu o código.
Recommendation: ler `SECRET_KEY` e credenciais SMTP do ambiente em um módulo `config`; sem a variável, gerar chave aleatória em dev com aviso e falhar no boot em produção.

### [HIGH] Autenticação falsa e papel definido pelo cliente (AP-10)
File: routes/user_routes.py:210; routes/user_routes.py:52, 71-72, 119-122
Description: `login` devolve `'token': 'fake-jwt-token-' + str(user.id)` — previsível e nunca verificado por nenhum endpoint. `create_user` aceita `role` do corpo (`data.get('role', 'user')`), incluindo `'admin'`, e `update_user` permite trocar o `role` sem autenticação.
Impact: qualquer um "fabrica" o token de qualquer usuário trocando o número; qualquer cliente se cadastra como admin.
Recommendation: trocar por token assinado e com expiração (itsdangerous, já dependência do Flask) no mesmo campo `token`. Exigir autenticação/autorização nos endpoints de usuário quebraria clientes: fica como decisão do time (Remaining Issues).

### [HIGH] Configuração insegura com debugger exposto (AP-16)
File: app.py:11, 15, 34
Description: `app.run(debug=True, host='0.0.0.0', port=5000)` fixo; `SQLALCHEMY_DATABASE_URI = 'sqlite:///tasks.db'` fixo; `CORS(app)` libera qualquer origem sem configuração.
Impact: severidade elevada de MEDIUM para HIGH: o debugger interativo do Werkzeug fica acessível na rede, permitindo execução de código remoto em caso de exceção. Banco e porta não variam por ambiente.
Recommendation: módulo `config` lendo `FLASK_DEBUG` (padrão desligado), `HOST` (padrão `127.0.0.1`), `PORT`, `DATABASE_URL` e `CORS_ORIGINS` (padrão `*`, preservando o comportamento atual, mas explícito).

### [HIGH] Rotas acumulam todas as responsabilidades (AP-01)
File: routes/report_routes.py:1-223; routes/task_routes.py:1-299; routes/user_routes.py:1-211
Description: cada arquivo de rota registra endpoints, executa queries ORM (`Task.query...`, `db.session.commit()`), aplica regras e monta a serialização à mão. `report_routes.py` ainda atende dois domínios distintos: relatórios (`summary_report`, `user_report`) e CRUD de categorias (`get_categories`, `create_category`, `update_category`, `delete_category`, :157-223).
Impact: impossível testar a regra sem HTTP e banco; categorias ficam "escondidas" no blueprint de relatórios.
Recommendation: separar em controllers por domínio (task, user, category, report) e rotas finas; mover categorias para `routes/category_routes.py` mantendo os mesmos paths.

### [HIGH] Regra de negócio na camada de rota (AP-07)
File: routes/report_routes.py:12-101, 103-155; routes/task_routes.py:85-154, 156-223, 273-299; routes/task_routes.py:30-39
Description: `summary_report` (~90 linhas) calcula contagens por status/prioridade, atraso (`days_overdue`), atividade de 7 dias e taxa de conclusão por usuário; `user_report` conta status, `high_priority` (`t.priority <= 2`) e atraso; `task_stats` calcula `completion_rate`; `create_task`/`update_task` (70 e 68 linhas) misturam parsing, validação, consulta de FK e gravação. A regra de atraso é reimplementada nas rotas enquanto `Task.is_overdue()` (models/task.py:50-60) existe e não é usado.
Impact: qualquer mudança na definição de "atrasada" ou "concluída" precisa ser feita em vários handlers, e divergências já são possíveis.
Recommendation: regras da entidade no model (`Task.is_overdue`, `days_overdue`), agregações entre entidades em `services/report_service.py`, validação e orquestração em controllers.

### [HIGH] Exclusão de pai deixa filhos órfãos (AP-09)
File: routes/report_routes.py:211-223
Description: `delete_category` apaga a categoria sem tratar as tasks com `category_id` apontando para ela; o SQLite não aplica FK por padrão.
Impact: tasks passam a referenciar uma categoria inexistente (`GET /tasks` mostra `category_id: 4` com `category_name: null`).
Recommendation: anular `category_id` das tasks na mesma transação. Como isso altera dados observáveis em respostas posteriores e não está entre as exceções de contrato permitidas, **não será aplicado sem decisão do time** (registrado em Remaining Issues). Observação: `delete_user` (user_routes.py:140-148) apaga tasks e usuário em um único commit, portanto é atômico.

### [MEDIUM] Queries N+1 e carga total para contar (AP-11)
File: routes/task_routes.py:14, 42, 51, 275-281; routes/user_routes.py:12, 22; routes/report_routes.py:19-30, 53-56, 159-163
Description: `get_tasks` faz `User.query.get` e `Category.query.get` por task; `get_users` usa `len(u.tasks)` (lazy load por usuário); `summary_report` faz `Task.query.filter_by(user_id=u.id).all()` por usuário e 9 `count()` separados; `get_categories` faz um `count()` por categoria; `task_stats` e `summary_report` carregam todas as tasks para contar atrasadas em memória.
Impact: o número de queries cresce linearmente com tasks/usuários/categorias; `GET /tasks` com 1000 tasks faz até 2001 queries.
Recommendation: `joinedload`/`selectinload` para user/category, `GROUP BY` para contagens, filtro de atraso no SQL.

### [MEDIUM] Código duplicado (AP-12)
File: routes/task_routes.py:17-28, 30-39, 71-80, 110, 166-213, 283-287; routes/user_routes.py:61, 71, 106, 120, 162-180; routes/report_routes.py:34-37, 132-135; utils/helpers.py:21, 57-108, 75, 110-111; models/task.py:39
Description: a regra de atraso aparece em 6 lugares; a serialização de task é refeita à mão em `get_tasks` e `get_user_tasks` apesar de `Task.to_dict()`; a lista de status válidos aparece em 5 pontos e a de roles em 3; a regex de e-mail em 3; a validação de task é duplicada entre `create_task` e `update_task`, e `process_task_data` (helpers) é uma terceira versão não usada.
Impact: as cópias já divergem (ex.: `update_task` não valida tipo do título; `parse_date` aceita `dd/mm/aaaa`, as rotas não).
Recommendation: constantes e invariantes no model, um validador por entidade no controller, serialização única.

### [MEDIUM] APIs deprecated e legacy (AP-13)
File: ver tabela "Deprecated APIs"
Description: `datetime.utcnow()` (deprecated desde Python 3.12; ambiente local em 3.14) em 17 pontos, inclusive como `default`/`onupdate` das colunas; `Model.query.get()` (legacy no SQLAlchemy 2.0) em 16 pontos; `Model.query.filter_by()` (legacy) em todo o código.
Impact: `DeprecationWarning` em runtime e remoção futura; `Query.get` emite `LegacyAPIWarning`.
Recommendation: helper `utcnow()` com `datetime.now(timezone.utc)` (sem tzinfo, para preservar o formato serializado), `db.session.get(Model, id)` e `db.session.execute(select(...))`.

### [MEDIUM] Tratamento de erro inadequado (AP-14)
File: routes/task_routes.py:13, 62, 137, 151, 204, 221, 236; routes/user_routes.py:87, 130, 149; routes/report_routes.py:186, 207, 222; utils/helpers.py:46, 49, 88; services/notification_service.py:23
Description: vários `except:` sem tipo (inclusive capturando `KeyboardInterrupt`/`SystemExit`), o mesmo bloco try/rollback/500 copiado em todos os handlers e nenhum handler central; erros são apenas impressos com `print`.
Impact: falhas reais são engolidas sem stack trace; exceções fora dos blocos (ex.: TypeError em validação) caem no 500 HTML padrão do Flask, fora do envelope `{"error": ...}`.
Recommendation: exceções de domínio (`NotFoundError`, `ValidationError`, `ConflictError`) traduzidas por um error handler central, com log completo e mensagem genérica no 500, preservando o envelope `{"error": ...}` e os 404/405 do framework.

### [MEDIUM] Validação de entrada ausente ou inconsistente (AP-15)
File: routes/task_routes.py:96, 113, 167, 182, 261, 264; routes/report_routes.py:196-197; routes/user_routes.py:103, 125; routes/report_routes.py:180, 202
Description: `create_task` compara `priority < 1` sem checar tipo (string → TypeError → 500); `update_task` faz `len(data['title'])` e `data['priority'] < 1` sem checar tipo; `search_tasks` faz `int(priority)`/`int(user_id)` sem tratamento (→ 500); `update_category` faz `'name' in data` com `data` possivelmente `None` (→ 500); `update_user` aceita `name` vazio e `active` de qualquer tipo; `color` de categoria nunca é validado apesar de `is_valid_color` existir.
Impact: entradas inválidas geram 500 em vez de 400, e dados inconsistentes são gravados.
Recommendation: validação explícita no controller; entradas que hoje causam 500 passam a 400 (ver Contract Changes). Regras novas que hoje são aceitas com 2xx (nome vazio, cor, tipo de `active`) **não** serão impostas para não quebrar clientes (Remaining Issues).

### [MEDIUM] Estado mutável e dependências fixas no serviço (AP-08)
File: services/notification_service.py:5-10, 31-36
Description: `NotificationService` instancia a própria configuração SMTP no construtor e acumula `self.notifications` em memória sem limite nem expiração. Severidade reduzida de HIGH para MEDIUM porque a classe nunca é instanciada (ver AP-20).
Impact: se fosse ligada, vazaria memória e seria impossível testar sem SMTP real.
Recommendation: como o serviço é código morto, removê-lo; se o time precisar de notificação, reintroduzir com gateway injetável e configuração vinda do ambiente.

### [LOW] Magic numbers e strings (AP-18)
File: routes/task_routes.py:96-104, 113, 182; routes/user_routes.py:64, 115; routes/report_routes.py:24-28, 45, 129, 180; models/task.py:12, 46
Description: limites `3`/`200` de título, `1..5` de prioridade, `<= 2` como "alta prioridade", senha mínima `4`, janela de `7` dias, cor `'#000000'`. As constantes `MAX_TITLE_LENGTH`, `MIN_PASSWORD_LENGTH` etc. existem em utils/helpers.py:110-116, mas não são usadas.
Impact: regra espalhada e difícil de ajustar.
Recommendation: constantes nomeadas junto às entidades.

### [LOW] Nomenclatura ruim (AP-19)
File: routes/task_routes.py:16, 242; routes/user_routes.py:14; routes/report_routes.py:24-28, 55; models/category.py:14; models/task.py:45
Description: `t`, `u`, `c`, `d`, `p`, `p1`..`p5` fora de laços curtos; `query` em `search_tasks` designa o texto buscado e convive com `Task.query`; módulo genérico `utils/helpers.py`; `type(tags) == list` em vez de `isinstance`.
Impact: leitura mais lenta e ambiguidade.
Recommendation: nomes descritivos ao reescrever controllers.

### [LOW] Código morto e dependências não usadas (AP-20)
File: app.py:7; routes/task_routes.py:7; routes/user_routes.py:6; routes/report_routes.py:7-8; models/task.py:3, 38-48; models/user.py:34-38; utils/helpers.py:1-116; services/notification_service.py:1-48; requirements.txt:4-6
Description: imports não usados (`os, sys, json, datetime`→ só `datetime` usado em app.py; `json, os, sys, time`; `hashlib, json`; `format_date, calculate_percentage, json`; `json`); `Task.validate_status`, `validate_priority`, `User.is_admin` sem chamadas; `utils/helpers.py` inteiro sem uso efetivo; `NotificationService` nunca instanciado; `marshmallow`, `requests` e `python-dotenv` declarados e nunca importados.
Impact: ruído, superfície de dependências maior e falsa impressão de funcionalidades existentes.
Recommendation: remover. `python-dotenv` passa a ser usado de fato pelo módulo de config para carregar `.env`.

### [LOW] Log com print (AP-21)
File: routes/task_routes.py:149, 153, 219, 234; routes/user_routes.py:83, 89, 147; services/notification_service.py:21, 24; utils/helpers.py:39-41
Description: eventos e erros da aplicação registrados com `print`, sem nível nem contexto.
Impact: sem filtragem por nível nem integração com coletores de log.
Recommendation: `logging` com logger por módulo. Os `print` de `seed.py` são saída de CLI e ficam.

## Deprecated APIs
| API | File | Since | Modern equivalent |
|---|---|---|---|
| `datetime.utcnow()` (deprecated) | models/category.py:11; models/task.py:15, 16, 52; models/user.py:14; routes/task_routes.py:31, 72, 215, 285; routes/user_routes.py:172; routes/report_routes.py:35, 42, 45, 71, 133; utils/helpers.py:38; services/notification_service.py:35; seed.py:66-74 | Python 3.12 | `datetime.now(timezone.utc)` |
| `Model.query.get(id)` (legacy) | routes/task_routes.py:42, 51, 67, 117, 122, 158, 188, 195, 227; routes/user_routes.py:29, 94, 136, 155; routes/report_routes.py:105, 192, 213 | SQLAlchemy 2.0 | `db.session.get(Model, id)` |
| `Model.query.filter_by/filter/all/count` (legacy) | routes/*.py (todas as consultas); seed.py:11-13, 94-96 | SQLAlchemy 2.0 | `db.session.execute(select(Model)...)` |

Verificado e não encontrado: `@app.before_first_request`, `FLASK_ENV`, `flask.json.JSONEncoder`, `flask.__version__`, `imp`/`distutils`/`pkg_resources`, `asyncio.get_event_loop`.

## Proposed Structure
```
task-manager-api/
├── app.py                      composition root: create_app(); `python app.py` continua funcionando
├── config/
│   └── settings.py             env: SECRET_KEY, DATABASE_URL, HOST, PORT, FLASK_DEBUG, CORS_ORIGINS, APP_ENV
├── database.py                 instância db (mantida)
├── exceptions.py               NotFoundError, ValidationError, ConflictError, AuthError
├── models/
│   ├── task.py                 constantes, is_overdue, days_overdue, to_dict
│   ├── user.py                 hash forte, to_dict sem senha
│   └── category.py
├── services/
│   ├── report_service.py       agregações entre Task/User/Category
│   └── auth_service.py         emissão de token assinado
├── controllers/
│   ├── task_controller.py
│   ├── user_controller.py
│   ├── category_controller.py
│   └── report_controller.py
├── routes/
│   ├── task_routes.py
│   ├── user_routes.py
│   ├── category_routes.py      (paths /categories, antes em report_routes)
│   └── report_routes.py
├── middlewares/
│   └── error_handler.py
├── seed.py
├── .env.example
└── requirements.txt
(removidos: utils/, services/notification_service.py)
```

## Contract Changes Requiring Approval
| Endpoint | Before | After | Reason |
|---|---|---|---|
| GET /users/<id>, POST /users, PUT /users/<id>, POST /login (`user`) | resposta inclui `password` (hash MD5) | campo `password` removido; demais campos iguais | AP-04 |
| POST /login | `token: "fake-jwt-token-<id>"` | `token`: string assinada (itsdangerous) com expiração, mesmo campo | AP-10 |
| POST /tasks | `priority` não numérico (ex.: `"alta"`, `"3"`) → 500 | 400 `{"error": "Prioridade inválida"}`; título não-string → 400 | AP-15 |
| PUT /tasks/<id> | `title` não-string ou `priority` não numérico → 500 | 400 com o mesmo envelope `{"error": ...}` | AP-15 |
| GET /tasks/search | `priority`/`user_id` não inteiros → 500 | 400 `{"error": "Parâmetro inválido"}` | AP-15 |
| PUT /categories/<id> | corpo JSON `null` (Content-Type JSON) → 500 | 400 `{"error": "Dados inválidos"}` (mesma mensagem dos outros PUT) | AP-15 |

================================
Total: 18 findings
================================
