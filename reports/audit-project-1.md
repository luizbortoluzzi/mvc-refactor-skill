================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1
Files:   4 analyzed | ~780 lines of code
Date:    2026-12-23

## Summary
CRITICAL: 6 | HIGH: 5 | MEDIUM: 4 | LOW: 4

## Endpoint inventory (base da validação da Fase 3)
| Método | Path | Handler | Arquivo:linha |
|---|---|---|---|
| GET | / | index | app.py:32 |
| GET | /produtos | controllers.listar_produtos | app.py:11 |
| GET | /produtos/busca | controllers.buscar_produtos | app.py:12 |
| GET | /produtos/<int:id> | controllers.buscar_produto | app.py:13 |
| POST | /produtos | controllers.criar_produto | app.py:14 |
| PUT | /produtos/<int:id> | controllers.atualizar_produto | app.py:15 |
| DELETE | /produtos/<int:id> | controllers.deletar_produto | app.py:16 |
| GET | /usuarios | controllers.listar_usuarios | app.py:18 |
| GET | /usuarios/<int:id> | controllers.buscar_usuario | app.py:19 |
| POST | /usuarios | controllers.criar_usuario | app.py:20 |
| POST | /login | controllers.login | app.py:21 |
| POST | /pedidos | controllers.criar_pedido | app.py:23 |
| GET | /pedidos | controllers.listar_todos_pedidos | app.py:24 |
| GET | /pedidos/usuario/<int:usuario_id> | controllers.listar_pedidos_usuario | app.py:25 |
| PUT | /pedidos/<int:pedido_id>/status | controllers.atualizar_status_pedido | app.py:26 |
| GET | /relatorios/vendas | controllers.relatorio_vendas | app.py:28 |
| GET | /health | controllers.health_check | app.py:30 |
| POST | /admin/reset-db | reset_database | app.py:47 |
| POST | /admin/query | executar_query | app.py:59 |

## Findings

### [CRITICAL] Injeção de SQL (AP-02)
File: models.py:28, 47-50, 57-61, 68, 92, 109-111, 126-129, 140, 148-151, 155, 157-161, 163-166, 174, 188, 192, 220, 224, 279-281, 289-299
Description: Praticamente todas as queries são montadas por concatenação de strings com valores vindos do cliente: `login_usuario` monta `"... WHERE email = '" + email + "' AND senha = '" + senha + "'"` (109-111); `buscar_produtos` concatena `termo` e `categoria` em `LIKE '%" + termo + "%'` (289-299); `criar_produto`/`atualizar_produto`/`criar_usuario` concatenam `nome`, `descricao`, `categoria`, `email`, `senha` (47-50, 57-61, 126-129); `atualizar_status_pedido` concatena `novo_status` (279-281); `criar_pedido` concatena `item["produto_id"]` e `item["quantidade"]` vindos do JSON (140, 155-166).
Impact: `POST /login` com `{"email": "' OR 1=1 --", "senha": "x"}` autentica como o primeiro usuário (Admin) sem senha. `GET /produtos/busca?q=...` permite ler qualquer tabela via `UNION` (inclusive senhas). Como efeito colateral, um produto legítimo com apóstrofo no nome (ex.: o próprio seed tem `Monitor 27''`) gera erro 500 ao ser criado via API.
Recommendation: PB-02 — placeholders `?` com parâmetros separados em todas as queries; filtros dinâmicos de busca montados só com fragmentos constantes.

### [CRITICAL] Endpoint perigoso sem proteção (AP-05)
File: app.py:47-57, 59-78
Description: `POST /admin/reset-db` (`reset_database`) apaga as quatro tabelas, e `POST /admin/query` (`executar_query`) executa `cursor.execute(query)` com o SQL enviado no corpo (`dados.get("sql")`) e faz `commit`. Nenhum dos dois verifica identidade.
Impact: qualquer cliente que alcance a API apaga o banco ou lê/altera qualquer dado (`{"sql": "SELECT * FROM usuarios"}` devolve todas as senhas). Observação: `GET /relatorios/vendas` também expõe dados financeiros sem autenticação (catálogo AP-05); proteger essa rota quebraria clientes atuais, por isso fica como decisão do time (ver AP-10).
Recommendation: PB-05 — middleware `requer_admin` com header `X-Admin-Token` comparado em tempo constante com `ADMIN_TOKEN` do ambiente; sem a variável, a rota fica bloqueada.

### [CRITICAL] Exposição de dados sensíveis (AP-04)
File: models.py:83, 99; controllers.py:286-289
Description: `get_todos_usuarios` e `get_usuario_por_id` incluem `"senha": row["senha"]` no dicionário serializado por `GET /usuarios` e `GET /usuarios/<id>`. `health_check` devolve `"db_path": "loja.db"`, `"debug": True` e `"secret_key": "minha-ch..."` em `GET /health`.
Impact: qualquer cliente obtém a senha (em texto puro, ver AP-06) de todos os usuários, inclusive do Admin, e a SECRET_KEY da aplicação, numa rota de health que normalmente fica pública para monitoramento.
Recommendation: PB-04 — serializador único por entidade com lista de campos públicos (sem `senha`); remover `secret_key` e `db_path` do `/health`.

### [CRITICAL] Credenciais hardcoded (AP-03)
File: app.py:7; controllers.py:289; database.py:75-83
Description: `app.config["SECRET_KEY"] = "minha-ch..."` fixo no código e repetido literalmente no `/health`. O seed em `get_db` cria `admin@loja.com` com senha `"admin1..."` e tipo `admin`, e roda automaticamente em qualquer ambiente sempre que a tabela `produtos` estiver vazia.
Impact: a chave está comprometida (commitada no repositório e servida por HTTP). Qualquer instalação nova nasce com uma conta admin de senha conhecida.
Recommendation: PB-03 — `config/settings.py` lendo `SECRET_KEY` do ambiente (aleatória com aviso em desenvolvimento, obrigatória em produção); seed em módulo próprio, executado só quando habilitado (`SEED_DB`, padrão ligado em desenvolvimento para preservar o comportamento do README). Rotacionar a chave antiga.

### [CRITICAL] Senha em texto puro (AP-06)
File: models.py:109-111, 126-129; database.py:75-83
Description: `criar_usuario` grava `senha` exatamente como recebida; `login_usuario` compara a senha dentro do `WHERE` (`AND senha = '" + senha + "'`); o seed grava `"123456"`, `"senha123"` etc. em claro.
Impact: qualquer vazamento do banco (ou do `/usuarios`, ou do `/admin/query`) entrega as senhas reais dos clientes, que costumam ser reutilizadas em outros serviços.
Recommendation: PB-06 — `werkzeug.security.generate_password_hash`/`check_password_hash` (já vem com o Flask); buscar o usuário por email e verificar o hash em Python; migrar no boot as linhas em texto puro de um `loja.db` existente.

### [CRITICAL] God File / responsabilidades misturadas (AP-01)
File: models.py:1-314; controllers.py:1-292; app.py:1-88; database.py:7-86
Description: `models.py` atende quatro domínios (produtos, usuários, pedidos, relatório), contém SQL, serialização repetida e regra de negócio (faixas de desconto em `relatorio_vendas`, 256-262; validação de estoque e cálculo de total em `criar_pedido`, 133-169). `controllers.py` atende cinco domínios, executa SQL direto (`health_check`, 266-274) e dispara "notificações" (208-210). `app.py` mistura config (7-9), roteamento (11-45), acesso a dados (`reset_database`, `executar_query`) e entry point. `database.py` faz conexão, schema e seed na mesma função `get_db`.
Impact: nenhuma regra pode ser testada isoladamente; qualquer mudança em um domínio toca arquivos compartilhados por todos; não há onde colocar autenticação ou tratamento de erro central.
Recommendation: PB-01 — dividir por domínio e depois por camada: config → database → models → services → controllers → routes → middlewares → app.

### [HIGH] Configuração insegura — debug exposto na rede (AP-16, elevado de MEDIUM)
File: app.py:8, 9, 88; database.py:5
Description: `app.config["DEBUG"] = True` e `app.run(host="0.0.0.0", port=5000, debug=True)` fixos; `CORS(app)` libera qualquer origem sem decisão registrada; `db_path = "loja.db"` e a porta 5000 são fixos.
Impact: severidade elevada para HIGH porque o debugger interativo do Werkzeug fica acessível em todas as interfaces de rede — uma exceção em qualquer rota abre um console Python remoto. Não é possível mudar porta, banco ou modo sem editar código.
Recommendation: PB-03 — `DEBUG` falso por padrão, `HOST` padrão `127.0.0.1`, `PORT`, `DATABASE_PATH` e `CORS_ORIGINS` do ambiente (CORS mantém `*` por padrão para não quebrar clientes, agora como decisão explícita e configurável).

### [HIGH] Escrita em múltiplas etapas sem transação (AP-09)
File: models.py:133-169, 65-70
Description: `criar_pedido` verifica estoque (144) em uma passada e só depois insere o pedido (148-151), os itens (157-161) e decrementa o estoque (163-166) em outra, sem `rollback`. Entre a verificação e o `UPDATE` não há atomicidade. `deletar_produto` apaga o produto e deixa `itens_pedido` apontando para ele.
Impact: uma exceção no meio do segundo laço deixa o pedido gravado pela metade na conexão global (AP-08), e o próximo `commit` de qualquer outro request persiste esse estado parcial. Dois pedidos simultâneos podem vender o mesmo estoque (estoque negativo). Pedidos antigos passam a mostrar `"Desconhecido"` após deletar o produto.
Recommendation: PB-09 — `with db:` (commit/rollback) num service de pedido, com `UPDATE ... WHERE id = ? AND estoque >= ?` e checagem de `rowcount`. A deleção de produto com itens vinculados mantém o comportamento atual (o `"Desconhecido"` faz parte do contrato), registrado em Remaining Issues.

### [HIGH] Estado global mutável e conexão compartilhada (AP-08)
File: database.py:4-11
Description: `db_connection` é global, criada uma vez com `sqlite3.connect(db_path, check_same_thread=False)` e reutilizada por todos os requests e threads; todos os módulos chamam `get_db()` diretamente, sem forma de substituir a conexão em teste.
Impact: o servidor do Flask é multithread; requests concorrentes compartilham a mesma conexão e a mesma transação implícita (causa do estado parcial descrito em AP-09). Testes não conseguem usar um banco isolado.
Recommendation: PB-08 — conexão por request em `flask.g`, fechada no `teardown_appcontext`; schema/seed em função de inicialização chamada no boot; models recebem a conexão como parâmetro.

### [HIGH] Regra de negócio na camada errada (AP-07)
File: models.py:133-169, 256-262; controllers.py:208-210, 247-250, 264-290; app.py:47-78
Description: o "model" `criar_pedido` orquestra três tabelas e regra de estoque/total; `relatorio_vendas` (model) decide as faixas de desconto (10%/5%/2%). O controller `criar_pedido` dispara efeitos externos (email/SMS/push via `print`) e `atualizar_status_pedido` decide notificações por status. `health_check` (controller) e as rotas admin em `app.py` executam SQL.
Impact: a regra de desconto e a criação de pedido não podem ser testadas sem banco e sem Flask; trocar o mecanismo de notificação exige editar controllers.
Recommendation: PB-07 — `services/pedido_service.py` (transação + estoque), `services/relatorio_service.py` (faixas de desconto), `services/notificacao_service.py` (efeitos externos); SQL só em models.

### [HIGH] Autenticação ausente (AP-10)
File: controllers.py:167-186; app.py:11-30
Description: `login` devolve os dados do usuário e `"Login OK"`, mas não emite token nem sessão, e nenhum endpoint verifica identidade: `GET /usuarios`, `GET /pedidos`, `PUT /pedidos/<id>/status`, `DELETE /produtos/<id>` e `GET /relatorios/vendas` são públicos.
Impact: qualquer cliente lista todos os pedidos, altera status, apaga produtos e lê o faturamento.
Recommendation: exigir autenticação nessas rotas quebraria os clientes atuais (guideline de contrato). A Fase 3 não fará isso: fica registrado como decisão do time em Remaining Issues. O cadastro não aceita `tipo` vindo do cliente (controllers.py:160), o que foi verificado e está correto.

### [MEDIUM] Tratamento de erro inadequado (AP-14)
File: controllers.py:10-12, 21-22, 60-62, 95-96, 108-109, 125-126, 133-134, 143-144, 164-165, 185-186, 218-220, 226-227, 234-235, 254-255, 261-262, 291-292; app.py:77-78; models.py:275-283
Description: o mesmo `except Exception as e: return jsonify({"erro": str(e)}), 500` está copiado em 16 handlers (e `"detalhes": str(e)` no health). `atualizar_status_pedido` responde 200 "Status atualizado" mesmo quando o pedido não existe (o `UPDATE` não afeta linhas e `models.atualizar_status_pedido` sempre devolve `True`).
Impact: mensagens internas do SQLite e do Python (nomes de tabela, colunas, trechos da query) chegam ao cliente e ajudam a explorar a injeção (AP-02). Erros 415/400 do Flask viram 500.
Recommendation: PB-12 — exceções de domínio (`ValidationError`, `NotFoundError`) e um handler central que devolve `{"erro": ...}` com status correto, preserva 404/405 do framework e loga o erro inesperado com mensagem genérica. O 200 para pedido inexistente é contrato atual e fica em Remaining Issues.

### [MEDIUM] Validação de entrada ausente ou inconsistente (AP-15)
File: controllers.py:26-54, 66-90, 113-121, 148-158, 169-171, 190-201, 239-240; models.py:139-146
Description: `preco < 0` e `estoque < 0` (43-46, 87-90) sem checar tipo — string gera `TypeError`/500; `len(nome)` em não-string idem. `float(preco_min)` (118-121) gera 500 com `abc`. `login` e `atualizar_status_pedido` chamam `dados.get` sem checar se o corpo existe (170, 240). Itens do pedido não são validados: `item["produto_id"]` sem a chave gera `KeyError`/500, e `quantidade` negativa ou zero é aceita (models.py:144 só compara com o estoque). O update não aplica as regras de categoria e tamanho do nome que o create aplica (47-54 vs. 87-90). Email sem formato nem unicidade.
Impact: entradas inválidas comuns viram 500 com stack textual; um pedido com `quantidade: -5` aumenta o estoque e gera total negativo; produtos podem ser atualizados com categoria inválida.
Recommendation: PB-13 — validadores por entidade preservando a ordem e o texto das mensagens existentes; entradas que hoje geram 500 passam a 400. Quantidade ≤ 0, regras faltantes no update e unicidade de email mudariam respostas hoje bem-sucedidas: ficam como decisão do time em Remaining Issues.

### [MEDIUM] Código duplicado (AP-12)
File: models.py:12-21, 31-40, 304-313; models.py:79-86, 95-102; models.py:171-201 vs 203-233; controllers.py:28-46 vs 72-90; controllers.py:242 vs models.py:247-253
Description: o mapeamento linha → dicionário de produto aparece três vezes, o de usuário duas; `get_pedidos_usuario` e `get_todos_pedidos` são a mesma função com outro `WHERE`; as validações de produto são copiadas entre create e update; a lista de status existe no controller e, parcialmente, como literais no relatório.
Impact: a exposição de `senha` (AP-04) precisou ser "esquecida" em dois lugares; uma correção numa cópia não chega à outra.
Recommendation: PB-04 (um serializador por entidade) e PB-13 (validação e constantes de status/categoria únicas).

### [MEDIUM] Queries N+1 (AP-11)
File: models.py:187-193, 219-225, 154-156, 239-254
Description: `get_pedidos_usuario` e `get_todos_pedidos` fazem uma query de itens por pedido (`cursor2`) e uma query de produto por item (`cursor3`); `criar_pedido` relê o preço de cada produto no segundo laço (155); `relatorio_vendas` faz cinco queries separadas para contagens que cabem em uma.
Impact: `GET /pedidos` executa 1 + P + I queries (P pedidos, I itens); cresce linearmente com o histórico e é a rota mais pesada da API.
Recommendation: PB-11 — uma query com `LEFT JOIN itens_pedido` + `LEFT JOIN produtos` e `COALESCE(nome, 'Desconhecido')`, agrupada em memória na mesma ordem (`ORDER BY p.id, i.id`); contagens por status com `SUM(CASE ...)`/`GROUP BY`.

### [LOW] Log com print (AP-21)
File: app.py:56, 83-86; controllers.py:8, 11, 57, 61, 106, 161, 179, 182, 208-210, 219, 248, 250
Description: 19 chamadas `print` usadas como log de aplicação, sem nível nem contexto; `criar_usuario` e `login` registram o email do usuário (161, 179, 182); as "notificações" de email/SMS/push são apenas `print`.
Impact: não há como filtrar por nível nem desligar em produção; dados pessoais vão para stdout.
Recommendation: PB-16 — `logging` com logger por módulo; emails mascarados ou omitidos.

### [LOW] Magic numbers e strings (AP-18)
File: models.py:257-262, 150, 247-253; controllers.py:47-52, 242; app.py:36; controllers.py:285
Description: faixas `> 10000`, `* 0.1`, `> 5000`, `* 0.05`, `> 1000`, `* 0.02` soltas no relatório; status `'pendente'`, `'aprovado'`, `'cancelado'` como literais; limites de nome `2`/`200` e lista de categorias inline; versão `"1.0.0"` repetida em dois arquivos.
Impact: mudar uma faixa de desconto ou adicionar um status exige caçar literais em vários arquivos.
Recommendation: PB-13 — constantes nomeadas (`FAIXAS_DESCONTO`, `STATUS_VALIDOS`, `CATEGORIAS_VALIDAS`, `API_VERSION`).

### [LOW] Nomenclatura ruim (AP-19)
File: models.py:24, 54, 65, 89, 187-193, 219-225; controllers.py:14, 56, 64, 98, 136, 160
Description: parâmetro e variável `id` sombreiam o builtin; `cursor2`, `cursor3`, `prod`, `e` não descrevem o conteúdo; nomes misturam idiomas (`get_todos_produtos`, `health_check` ao lado de `listar_produtos`).
Impact: leitura mais difícil e risco de usar o builtin `id` por engano.
Recommendation: nomes descritivos em português, consistentes por camada (`produto_id`, `listar`, `buscar_por_id`), mantendo os paths HTTP.

### [LOW] Código morto e imports não usados (AP-20)
File: database.py:2; models.py:2; app.py:7; controllers.py:268
Description: `import os` (database.py) e `import sqlite3` (models.py) nunca são usados; `SECRET_KEY` é configurada mas a aplicação não usa sessão, `flash` nem assinatura; `cursor.execute("SELECT 1")` no health é imediatamente sobrescrito pela query seguinte.
Impact: ruído e falsa impressão de que existe sessão assinada.
Recommendation: PB-16 — remover imports e a query redundante; `SECRET_KEY` passa a vir do ambiente (PB-03).

## Deprecated APIs
None detected. Verificado contra Flask 3.1.1 e Python 3.12+: `@app.before_first_request`, `FLASK_ENV`, `flask.json.JSONEncoder`, `flask.__version__`, `datetime.utcnow()`/`utcfromtimestamp()`, `imp`, `distutils`, `pkg_resources`, `asyncio.get_event_loop()` — nenhuma ocorrência (grep em todos os `.py`). O projeto não usa SQLAlchemy. `flask-cors` 5.0.1 é usado via `CORS(app)`, API atual. A checagem dinâmica com `-W error::DeprecationWarning` será feita na Fase 3, num ambiente temporário.

## Proposed Structure
```
code-smells-project/
├── app.py                         # composition root: create_app(); `python app.py` continua funcionando
├── errors.py                      # exceções de domínio (ValidationError, NotFoundError, ForbiddenError)
├── config/
│   ├── __init__.py
│   └── settings.py                # env: SECRET_KEY, ADMIN_TOKEN, DATABASE_PATH, HOST, PORT, DEBUG, APP_ENV, CORS_ORIGINS, SEED_DB
├── database/
│   ├── __init__.py
│   ├── connection.py              # conexão por request (flask.g) + teardown
│   ├── schema.py                  # CREATE TABLE + init_db()
│   └── seed.py                    # dados de exemplo (hash de senha) + migração de senhas em texto puro
├── models/
│   ├── __init__.py
│   ├── produto.py                 # SQL parametrizado + serializador de produto
│   ├── usuario.py                 # SQL + serializador sem senha + hash
│   ├── pedido.py                  # SQL com JOIN (sem N+1)
│   ├── relatorio.py               # agregados de vendas
│   └── admin.py                   # reset e execução de SQL administrativo
├── services/
│   ├── __init__.py
│   ├── pedido_service.py          # criação de pedido em transação, estoque atômico
│   ├── relatorio_service.py       # faixas de desconto
│   └── notificacao_service.py     # efeitos externos (email/SMS/push) via logger
├── controllers/
│   ├── __init__.py
│   ├── produto_controller.py
│   ├── usuario_controller.py
│   ├── pedido_controller.py
│   ├── relatorio_controller.py
│   ├── health_controller.py
│   └── admin_controller.py
├── validators/
│   ├── __init__.py
│   └── ...                        # validação por entidade (ordem e mensagens preservadas)
├── routes/
│   ├── __init__.py                # register_routes(app)
│   ├── produto_routes.py
│   ├── usuario_routes.py
│   ├── pedido_routes.py
│   ├── relatorio_routes.py
│   └── sistema_routes.py          # /, /health, /admin/*
├── middlewares/
│   ├── __init__.py
│   ├── error_handler.py           # handler central, envelope {"erro": ...}
│   └── admin_auth.py              # requer_admin (X-Admin-Token)
├── .env.example
├── .gitignore                     # .env, loja.db, __pycache__
├── requirements.txt
└── README.md
```
(A validação pode ficar dentro de `controllers/` se resultar em poucas funções; a decisão final será tomada ao implementar, sem criar camada vazia.)

## Contract Changes Requiring Approval
| Endpoint | Before | After | Reason |
|---|---|---|---|
| GET /usuarios, GET /usuarios/<id> | cada usuário inclui `senha` | campo `senha` removido; demais campos iguais | AP-04 (exceção 1) |
| GET /health | inclui `secret_key` e `db_path` | campos removidos | AP-04/AP-03 (exceção 1) |
| GET /health | `"debug": true`, `"ambiente": "producao"` fixos | refletem a configuração real (`DEBUG`, `APP_ENV`); com o padrão novo, `debug: false` | valor fixo deixou de ser verdadeiro após AP-16 (exceção 5) |
| POST /admin/reset-db, POST /admin/query | públicos | exigem header `X-Admin-Token` igual a `ADMIN_TOKEN`; sem token ou com token errado → 403 `{"erro": "Acesso negado"}`; sem `ADMIN_TOKEN` configurado → sempre 403. Com token válido, comportamento original (inclusive o erro do SQL em `/admin/query`) | AP-05 (exceção 2) |
| Todas as rotas, erro inesperado | 500 `{"erro": "<str(e)>"}` (health: `"detalhes": "<str(e)>"`) | 500 `{"erro": "Erro interno do servidor"}` (health: `"detalhes": "Erro interno do servidor"`); detalhe só no log | AP-14 (exceção 5) |
| POST /produtos, PUT /produtos/<id>, POST /usuarios, POST /login, POST /pedidos, PUT /pedidos/<id>/status, POST /admin/query — corpo ausente, malformado ou não-objeto | 500 com mensagem interna | 400 `{"erro": "Dados inválidos"}` (PUT /produtos mantém o 404 antes da validação do corpo) | AP-15 (exceção 4) |
| POST /produtos, PUT /produtos/<id> — `preco`/`estoque` não numéricos ou `nome` não texto | 500 (`TypeError`) | 400 `{"erro": "Preço deve ser numérico"}` / `"Estoque deve ser numérico"` / `"Nome deve ser texto"` | AP-15 (exceção 4) |
| GET /produtos/busca — `preco_min`/`preco_max` não numéricos | 500 (`ValueError`) | 400 `{"erro": "preco_min deve ser numérico"}` / `"preco_max deve ser numérico"` | AP-15 (exceção 4) |
| POST /pedidos — item sem `produto_id`/`quantidade`, com valores não numéricos, ou `usuario_id` não inteiro | 500 (`KeyError`/`TypeError`/erro de SQL) | 400 `{"erro": "Item de pedido inválido", "sucesso": false}` / `{"erro": "Usuario ID inválido"}` | AP-15 (exceção 4) |
| POST /produtos, PUT /produtos/<id>, POST /usuarios, POST /login, GET /produtos/busca — valores com apóstrofo (ex.: `Monitor 27''`) | 500 (SQL quebrado pela concatenação) | processados normalmente (201/200/401 conforme o caso) | consequência direta da correção de AP-02 |

Observações sem mudança de contrato: o login passa a verificar hash (PB-06), mas a resposta é idêntica; um `loja.db` existente tem as senhas em texto puro migradas para hash no boot. Pedidos continuam listados na mesma ordem e com o mesmo formato após a eliminação do N+1.

================================
Total: 19 findings
================================
