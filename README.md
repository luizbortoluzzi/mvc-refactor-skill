# MVC Refactor Skill

[![CI](https://github.com/luizbortoluzzi/mvc-refactor-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/luizbortoluzzi/mvc-refactor-skill/actions/workflows/ci.yml)
[![Claude Code Skill](https://img.shields.io/badge/Claude%20Code-skill-d97757.svg)](https://docs.anthropic.com/en/docs/claude-code/skills)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Skill `refactor-arch`: auditoria e refatoração de backends para MVC.

Entrega do desafio "Criação de Skills — Refatoração Arquitetural Automatizada" (MBA em Engenharia de Software com IA, Full Cycle). O enunciado está no [repositório base](https://github.com/devfullcycle/mba-ia-refactor-projects-skill).

A skill, feita para o Claude Code, analisa um backend, gera um relatório de anti-patterns com severidade, arquivo e linha, pede confirmação e refatora para MVC, comparando as respostas da API antes e depois.

| Projeto | Stack | Findings | Relatório |
|---|---|---|---|
| [code-smells-project](code-smells-project/) | Python + Flask 3.1.1 | 19 | [audit-project-1.md](reports/audit-project-1.md) |
| [ecommerce-api-legacy](ecommerce-api-legacy/) | Node.js + Express 4 | 19 | [audit-project-2.md](reports/audit-project-2.md) |
| [task-manager-api](task-manager-api/) | Python + Flask 3.0.0 + SQLAlchemy | 18 | [audit-project-3.md](reports/audit-project-3.md) |

- [A) Análise Manual](#a-análise-manual)
- [B) Construção da Skill](#b-construção-da-skill)
- [C) Resultados](#c-resultados)
- [D) Como Executar](#d-como-executar)
- [Desenvolvimento](#desenvolvimento)
- [Licença](#licença)

Veja também a [arquitetura](ARCHITECTURE.md) e o [histórico de versões](CHANGELOG.md).

---

## A) Análise Manual

Feita sobre o código original, antes de escrever a skill. As linhas se referem ao commit `6d1ce62`.

### Projeto 1: code-smells-project

| Severidade | Problema | Onde | Por que é relevante |
|---|---|---|---|
| CRITICAL | SQL Injection em quase todas as queries | `models.py:28, 47-50, 109-111, 289-297` | O login aceita `admin@loja.com' --` com qualquer senha |
| CRITICAL | `/admin/query` executa SQL do cliente e `/admin/reset-db` apaga o banco, sem autenticação | `app.py:47-78` | Controle total do banco para qualquer pessoa na rede |
| CRITICAL | Senhas em texto puro e devolvidas pela API; `SECRET_KEY` exposta no `/health` | `models.py:83, 99, 126-129`; `controllers.py:289`; `app.py:7` | Um `GET /usuarios` basta para obter todas as credenciais |
| HIGH | Conexão SQLite global compartilhada entre threads | `database.py:4-11` | Requests concorrentes dividem a mesma transação, e não há como isolar testes |
| HIGH | Regra de negócio e SQL na camada errada (descontos no model, SQL no controller) | `models.py:133-169, 256-262`; `controllers.py:264-274` | As regras não podem ser testadas sem banco e Flask |
| MEDIUM | N+1 na listagem de pedidos | `models.py:187-193, 219-225` | Uma query por pedido e outra por item |
| MEDIUM | Validação duplicada e divergente entre criar e atualizar produto | `controllers.py:28-54, 72-90` | O update aceita categorias que o create recusa |
| MEDIUM | `except Exception` repetido em 16 handlers, devolvendo `str(e)` | `controllers.py` | Vaza detalhes do banco e esconde a causa do erro |
| LOW | Faixas de desconto e listas de status como números e textos soltos | `models.py:257-262`; `controllers.py:52, 242` | Alterar uma regra exige procurar literais |
| LOW | `print` usado como log | `controllers.py`, `app.py` | Sem nível nem contexto; registra emails |

### Projeto 2: ecommerce-api-legacy

| Severidade | Problema | Onde | Por que é relevante |
|---|---|---|---|
| CRITICAL | God Class: conexão, schema, rotas, regras e SQL em `AppManager` | `src/AppManager.js:4-139` | Nenhuma parte pode ser testada ou alterada isoladamente |
| CRITICAL | Senha de banco e chave `pk_live_` no código | `src/utils.js:1-7` | Credenciais de produção no histórico do git |
| CRITICAL | Número do cartão e chave do gateway gravados no log | `src/AppManager.js:45` | Dado de cartão nunca deve ir para log |
| CRITICAL | "Criptografia" caseira e senha padrão `123456` | `src/utils.js:17-23`; `src/AppManager.js:68` | Só o começo da senha influencia o resultado, que é reversível |
| HIGH | Checkout grava em várias tabelas sem transação; a exclusão de usuário deixa órfãos | `src/AppManager.js:50-64, 131-137` | Uma falha no meio gera matrícula sem pagamento |
| MEDIUM | N+1 no relatório financeiro | `src/AppManager.js:83-127` | 1 + C + 2M queries (C cursos, M matrículas) |
| MEDIUM | Callback hell com contadores manuais | `src/AppManager.js:37-77, 86-122` | Erros ignorados e fluxo difícil de seguir |
| MEDIUM | `card` numérico derruba o processo | `src/AppManager.js:46` | Uma requisição inválida tira a API do ar |
| LOW | Variáveis `u`, `e`, `p`, `cid`, `cc` | `src/AppManager.js:29-33` | `e` é email, mas parece erro |
| LOW | `totalRevenue` e `globalCache` sem uso real | `src/utils.js:9-15` | Sugerem funções que não existem |

### Projeto 3: task-manager-api

| Severidade | Problema | Onde | Por que é relevante |
|---|---|---|---|
| CRITICAL | `to_dict()` devolve o hash da senha | `models/user.py:21` | Exposto em `/users/<id>` e `/login` |
| CRITICAL | Senha com MD5 sem salt | `models/user.py:27-32` | Quebrável com tabelas prontas |
| CRITICAL | `SECRET_KEY` e senha SMTP no código | `app.py:13`; `services/notification_service.py:9-10` | Segredos versionados |
| HIGH | Token falso `fake-jwt-token-<id>` | `routes/user_routes.py:210` | Qualquer pessoa pode forjar |
| HIGH | Regra de negócio e estatísticas nas rotas | `routes/report_routes.py:12-155`; `routes/task_routes.py:85-223` | As pastas sugerem camadas, mas as rotas fazem tudo |
| MEDIUM | N+1 em `/tasks`, `/users`, `/categories` e `/reports/summary` | `routes/task_routes.py:42, 51`; `routes/report_routes.py:56, 163` | Até 2 queries extras por task |
| MEDIUM | Regra de atraso reescrita em 6 pontos, embora `Task.is_overdue()` exista | `routes/*.py` | Uma mudança de regra exige editar 6 lugares |
| MEDIUM | APIs obsoletas: `datetime.utcnow()` e `Query.get()` | 17 e 16 ocorrências | A primeira é deprecated desde o Python 3.12; a segunda é legacy no SQLAlchemy 2.0 |
| LOW | Imports, helpers e dependências sem uso | `utils/helpers.py`; `requirements.txt:4-6` | Ruído e dependências desnecessárias |
| LOW | Números soltos (`<= 2`, `3`, `200`, `7`), com constantes prontas e ignoradas | `routes/*.py`; `utils/helpers.py:110-116` | A regra fica implícita |

---

## B) Construção da Skill

### Estrutura

```
.claude/skills/refactor-arch/
├── SKILL.md                              fluxo das 3 fases e regras gerais
└── references/
    ├── 01-project-analysis.md            Fase 1: detecção de stack, banco, domínio e arquitetura
    ├── 02-anti-patterns-catalog.md       Fase 2: 21 anti-patterns e tabela de APIs deprecated
    ├── 03-report-template.md             Fase 2: formato do relatório
    ├── 04-mvc-guidelines.md              Fase 3: camadas, dependências e exceções ao contrato
    ├── 05-refactoring-playbook.md        Fase 3: 16 transformações com antes e depois
    └── 06-validation.md                  Fase 3: baseline, comparação e limpeza
```

### Decisões de design

- **SKILL.md curto.** Ele define o fluxo; o conhecimento fica nas referências, lidas só na fase que precisa delas.
- **Contrato HTTP preservado.** Paths, status e campos não mudam, salvo cinco exceções de segurança. Cada uma aparece no relatório **antes** da confirmação, para que a pessoa saiba o que está aprovando.
- **Pausa real na Fase 2.** A skill imprime o relatório, pergunta e encerra o turno. O pedido inicial não vale como confirmação.
- **Validação por comparação.** Antes de editar, a skill grava as respostas do código original. Depois, repete as requisições e explica cada diferença.
- **Pendências declaradas.** O bloco final tem uma seção "Remaining Issues", e a skill não pode afirmar "zero anti-patterns" se restar algum.
- **Só execução explícita.** `disable-model-invocation: true` impede que uma refatoração desse porte comece sem ser pedida.

### Catálogo

| Severidade | Anti-patterns |
|---|---|
| CRITICAL | God Class, injeção, credenciais hardcoded, exposição de dados sensíveis, endpoint perigoso, senha fraca |
| HIGH | Regra na camada errada, estado global e acoplamento, escrita sem transação, autenticação falsa ou ausente |
| MEDIUM | N+1, duplicação, APIs deprecated, tratamento de erro, validação, configuração insegura, callback hell |
| LOW | Magic numbers, nomenclatura, código morto, log com `print` |

Os itens vieram da análise manual e foram generalizados. Cada um traz sinais observáveis ("query dentro de laço sobre o resultado de outra query") e, quando há risco de falso positivo, o que **não** é o problema.

### Como a skill se mantém agnóstica

- A detecção parte do manifesto de dependências e cobre sete linguagens.
- Os sinais descrevem conceitos, e os exemplos alternam Python e JavaScript.
- A estrutura-alvo se adapta: o monólito ganha todas as camadas; o projeto já organizado mantém suas pastas; a convenção do framework prevalece.
- Os três projetos usam cópias idênticas da skill, sem nenhum ajuste específico.

### Desafios

| Desafio | Solução |
|---|---|
| Corrigir segurança sem quebrar os clientes | Lista fechada de exceções, aprovadas na Fase 2. Exigir login em rotas públicas fica como decisão do time |
| Trocar `utcnow()` muda o formato das datas na API | O playbook mantém UTC sem fuso, igual ao já gravado no banco |
| Usuários com senha no formato antigo | Texto puro é migrado no boot; MD5 é regravado no próximo login |
| Transações no Node com uma única conexão SQLite | As transações entram em uma fila, para que requests simultâneos não se misturem |
| Porta já ocupada na máquina de teste | A skill usa outra porta e não encerra processos que não iniciou |

---

## C) Resultados

### Findings por severidade

| Projeto | CRITICAL | HIGH | MEDIUM | LOW | Total | Resolvidos |
|---|---|---|---|---|---|---|
| code-smells-project | 6 | 5 | 4 | 4 | **19** | 15 (3 parciais, 1 pendente) |
| ecommerce-api-legacy | 5 | 4 | 5 | 5 | **19** | 17 (2 parciais) |
| task-manager-api | 3 | 5 | 6 | 4 | **18** | 15 (2 parciais, 1 pendente) |

### Antes e depois

**code-smells-project:** de 4 arquivos na raiz para camadas completas.

```
ANTES                 DEPOIS
app.py                app.py            composition root
controllers.py        config/           settings
models.py             database/         connection, schema, seed
database.py           models/           produto, usuario, pedido, relatorio, admin
                      services/         pedido, relatorio, notificacao
                      controllers/      um por domínio + validação
                      routes/           um blueprint por domínio
                      middlewares/      error_handler, admin_auth
                      errors.py, security.py
```

**ecommerce-api-legacy:** a God Class foi dividida.

```
ANTES                 DEPOIS
src/app.js            src/app.js        composition root
src/AppManager.js     src/config/       settings
src/utils.js          src/database/     connection (promises + transações), schema, seed
                      src/models/       user, course, enrollment, payment, auditLog, report
                      src/services/     checkout, user, paymentGateway
                      src/controllers/  checkout, report, user
                      src/routes/       index
                      src/middlewares/  asyncHandler, requireAdmin, errorHandler
                      src/lib/          errors, logger, password
```

**task-manager-api:** as pastas existentes foram mantidas e as camadas que faltavam, criadas.

```
ANTES                 DEPOIS
app.py, database.py   app.py, database.py, exceptions.py
models/               models/           + regras e consultas da entidade
routes/               routes/           só HTTP; categorias em arquivo próprio
services/             services/         auth_service (notification_service, sem uso, removido)
utils/                (removido: sem uso)
                      config/           settings
                      controllers/      task, user, category, report
                      middlewares/      error_handler
```

### Comparação das respostas

Além da validação da própria skill, um script separado enviou a mesma sequência de requisições às versões original e refatorada, com casos de sucesso e de erro. Nos projetos 1 e 2, a versão refatorada recebeu o header `X-Admin-Token`.

| Projeto | Requisições | Idênticas | Erros 5xx antes → depois |
|---|---|---|---|
| code-smells-project | 53 | 43 | 3 → 0 |
| ecommerce-api-legacy | 13 | 10 | 0 → 0 |
| task-manager-api | 73 | 66 | 1 → 0 |

Todas as diferenças são intencionais ou consequência direta das correções:

- senha, chave e caminho do banco deixaram de aparecer nas respostas;
- entradas inválidas que causavam 500 agora recebem 400;
- valores com apóstrofo funcionam, e o login por SQL Injection passou de 200 para 401;
- o token falso virou um token assinado;
- a exclusão de usuário no projeto 2 remove matrículas e pagamentos, e a mensagem foi corrigida.

**Mudança que exige ação do cliente:** `/admin/*` (projeto 1), `/api/admin/financial-report` e `DELETE /api/users/:id` (projeto 2) agora exigem `X-Admin-Token`.

### Logs das aplicações refatoradas

Projeto 1, sem nenhuma variável de ambiente:

```
$ python app.py
WARNING config.settings: SECRET_KEY ausente: usando chave aleatória de desenvolvimento
WARNING config.settings: ADMIN_TOKEN ausente: rotas /admin/* ficarão bloqueadas
INFO database.seed: Banco populado com dados de exemplo
INFO __main__: Servidor iniciado em http://127.0.0.1:5000

GET /health     -> 200 {"ambiente":"development","counts":{"pedidos":0,"produtos":10,"usuarios":3},"database":"connected","debug":false,"status":"ok","versao":"1.0.0"}
GET /produtos/1 -> 200 {"dados":{"id":1,"nome":"Notebook Gamer","preco":5999.99,...},"sucesso":true}
POST /admin/reset-db (sem token) -> 403 {"erro":"Acesso negado"}
```

Projeto 2, com `PORT=5112 ADMIN_TOKEN=tok npm start`:

```
INFO Pagamento de 997 no cartão ****4111: PAID

GET /api/admin/financial-report (sem token) -> 401 Não autorizado
POST /api/checkout com "card": 4111         -> 400 Bad Request   (antes, derrubava o processo)
20 checkouts simultâneos                    -> 20 respostas 200, 20 matrículas novas no relatório
```

Projeto 3, sem nenhuma variável de ambiente:

```
$ python app.py
WARNING config.settings: SECRET_KEY ausente: usando chave aleatória de desenvolvimento (tokens emitidos deixam de valer a cada reinício)
 * Running on http://127.0.0.1:5000

GET /health         -> 200 {"status":"ok","timestamp":"2026-12-23 21:30:15.593978"}
GET /tasks/stats    -> 200 {"cancelled":1,"completion_rate":0.0,"done":0,"in_progress":0,"overdue":3,"pending":7,"total":8}
GET /reports/user/1 -> 200 {"statistics":{"total_tasks":5,"overdue":3,...},"user":{"id":1,...}}
```

### Checklist de validação

| Fase | Item | P1 | P2 | P3 |
|---|---|:-:|:-:|:-:|
| 1 | Linguagem detectada corretamente | ✅ | ✅ | ✅ |
| 1 | Framework detectado corretamente | ✅ | ✅ | ✅ |
| 1 | Domínio descrito corretamente | ✅ | ✅ | ✅ |
| 1 | Número de arquivos condiz com a realidade | ✅ 4 | ✅ 3 | ✅ 12 ¹ |
| 2 | Relatório segue o template | ✅ | ✅ | ✅ |
| 2 | Findings com arquivo e linhas exatos | ✅ | ✅ | ✅ ² |
| 2 | Ordenados de CRITICAL a LOW | ✅ | ✅ | ✅ |
| 2 | Mínimo de 5 findings | ✅ 19 | ✅ 19 | ✅ 18 |
| 2 | Detecção de APIs deprecated | ✅ nenhuma | ✅ transitivas | ✅ 3 |
| 2 | Pausa e pede confirmação | ✅ | ✅ | ✅ |
| 3 | Estrutura segue MVC | ✅ | ✅ | ✅ |
| 3 | Configuração em módulo próprio, sem hardcoded | ✅ | ✅ | ✅ |
| 3 | Models abstraem os dados | ✅ | ✅ | ✅ |
| 3 | Views/Routes separadas | ✅ | ✅ | ✅ |
| 3 | Controllers concentram o fluxo | ✅ | ✅ | ✅ |
| 3 | Error handling centralizado | ✅ | ✅ | ✅ |
| 3 | Entry point claro | ✅ | ✅ | ✅ |
| 3 | Aplicação inicia sem erros | ✅ | ✅ | ✅ |
| 3 | Endpoints originais respondem corretamente | ✅ | ✅ | ✅ |

¹ Não conta três `__init__.py` vazios.
² A tabela de APIs deprecated omitia duas ocorrências de `utcnow()` (`models/user.py:14` e `routes/report_routes.py:133`), acrescentadas à mão na revisão.

### Observações por stack

- **Monólito Flask:** foi onde a estrutura mais mudou. SQL Injection dominou o relatório.
- **Node/Express:** a skill concluiu corretamente que **não** havia SQL Injection, porque as queries já usavam `?`. Os problemas centrais eram callbacks, transações e dados de cartão no log. Também atualizou o `sqlite3` para a versão 6, que exige Node 20.17 ou superior.
- **Flask parcialmente organizado:** a skill não recriou a estrutura. Percebeu que `utils/` e `services/` eram código morto e que as regras estavam nas rotas.

### Limitações conhecidas

- As rotas comuns continuam públicas nos três projetos. Exigir autenticação quebraria os clientes atuais.
- Projeto 1: quantidade zero ou negativa em pedidos ainda é aceita, e cancelar um pedido não devolve o estoque.
- Projeto 2: JSON malformado ainda recebe a página de erro padrão do Express, com stack trace fora de `NODE_ENV=production`.
- Projeto 3: excluir uma categoria ainda deixa tasks apontando para ela.
- A skill tratou casos parecidos de forma diferente: protegeu a exclusão de usuário no projeto 2 e a deixou pública no 3; removeu os órfãos no projeto 2 e só os registrou nos outros. Uma próxima versão deve ter um critério mais explícito.
- Os segredos originais continuam no histórico do git. Em um sistema real, precisariam ser trocados.

---

## D) Como Executar

### Pré-requisitos

- [Claude Code](https://docs.anthropic.com/en/docs/claude-code/overview) instalado e autenticado
- Python 3.10+ com `venv` (testado com 3.14)
- Node.js 20.17+ (testado com 24)

### Executar a skill

O código deste repositório já está refatorado. Para ver a skill agir sobre o código original, restaure-o em uma branch separada:

```bash
git switch -c teste-skill
git rm -rq code-smells-project ecommerce-api-legacy task-manager-api
git checkout 6d1ce62 -- code-smells-project ecommerce-api-legacy task-manager-api
git checkout main -- {code-smells-project,ecommerce-api-legacy,task-manager-api}/.claude
```

Depois, em cada projeto:

```bash
cd code-smells-project      && claude "/refactor-arch"
cd ../ecommerce-api-legacy  && claude "/refactor-arch"
cd ../task-manager-api      && claude "/refactor-arch"
```

O caminho do relatório é opcional: `claude "/refactor-arch ../reports/audit-project-1.md"`. Ao fim da Fase 2, responda `y` para refatorar ou `n` para parar.

Para usar em outro projeto, copie a pasta `.claude/skills/refactor-arch/` para a raiz dele.

Os resultados deste repositório foram gerados em modo não interativo (`claude -p`): uma execução para as fases 1 e 2 e, depois da leitura dos relatórios, a retomada da mesma sessão com a resposta `y`.

### Rodar e validar as aplicações

```bash
# Projeto 1: http://127.0.0.1:5000
cd code-smells-project
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
ADMIN_TOKEN=token-de-teste .venv/bin/python app.py

curl http://127.0.0.1:5000/usuarios                                       # sem o campo senha
curl -i -X POST http://127.0.0.1:5000/admin/reset-db                      # 403
curl -X POST http://127.0.0.1:5000/login -H 'Content-Type: application/json' \
  -d "{\"email\": \"admin@loja.com' --\", \"senha\": \"x\"}"              # recusado (401)
```

```bash
# Projeto 2: http://127.0.0.1:3000 (requisições prontas em api.http)
cd ecommerce-api-legacy
npm install
ADMIN_TOKEN=token-de-teste npm start

curl -H 'X-Admin-Token: token-de-teste' http://127.0.0.1:3000/api/admin/financial-report
```

```bash
# Projeto 3: http://127.0.0.1:5000 (encerre o projeto 1 antes)
cd task-manager-api
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python seed.py
.venv/bin/python app.py

curl http://127.0.0.1:5000/tasks/stats
curl http://127.0.0.1:5000/users/1                                        # sem o campo password
```

As variáveis de ambiente estão descritas no README e no `.env.example` de cada projeto.

---

## Desenvolvimento

```bash
make install      # dependências dos três projetos e de desenvolvimento
make test         # sobe as três APIs em portas livres e roda os testes
make lint         # ruff
make sync-skill   # copia a skill de code-smells-project para os outros projetos
```

Edite a skill em `code-smells-project/` e rode `make sync-skill`: os testes falham se as cópias divergirem. Para rodar lint e testes a cada commit, use `.venv/bin/pre-commit install`.

```
├── .github/workflows/ci.yml   CI: lint e testes
├── ARCHITECTURE.md            fluxo da skill e estrutura produzida
├── CHANGELOG.md               histórico de versões
├── LICENSE                    MIT
├── Makefile                   comandos de desenvolvimento
├── pyproject.toml             metadados e configuração de pytest e ruff
├── code-smells-project/       projeto 1, com a skill em .claude/
├── ecommerce-api-legacy/      projeto 2, com a skill em .claude/
├── task-manager-api/          projeto 3, com a skill em .claude/
├── reports/                   relatórios de auditoria
└── tests/                     testes das três APIs
```

## Licença

[MIT](LICENSE) para a skill, a documentação, os testes e as alterações feitas neste repositório.

O código original dos três projetos e o enunciado vêm do [repositório base da Full Cycle](https://github.com/devfullcycle/mba-ia-refactor-projects-skill), que não declara licença, e não são cobertos por esta.
