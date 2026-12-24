================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   JavaScript (Node.js) + Express 4.22.1 (sqlite3 5.1.7)
Files:   3 analyzed | ~180 lines of code
Date:    2026-12-23

## Summary
CRITICAL: 5 | HIGH: 4 | MEDIUM: 5 | LOW: 5

## Findings

### [CRITICAL] God Class / God File (AP-01)
File: src/AppManager.js:4-138
Description: A classe `AppManager` acumula conexão (`new sqlite3.Database(':memory:')`, linha 7), schema e seed (`initDb`, linhas 10-23), registro de rotas (`setupRoutes`, linhas 25-138), SQL de cinco tabelas (users, courses, enrollments, payments, audit_logs), regra de negócio (aprovação de pagamento na linha 46, soma de receita nas linhas 108-110), integração externa simulada com gateway (linha 45) e serialização das respostas. Atende três domínios (checkout, relatório financeiro, usuários) no mesmo método.
Impact: Nenhuma parte pode ser testada isoladamente; qualquer mudança no checkout exige mexer no mesmo método que registra as rotas de relatório e de usuários. O nome não descreve nada do que a classe faz.
Recommendation: PB-01 — dividir em config, database, models (um por entidade), service de checkout, controllers por domínio, routes e middlewares.

### [CRITICAL] Credenciais hardcoded (AP-03)
File: src/utils.js:1-7
Description: O objeto `config` traz `dbPass: "senha_su..."`, `paymentGatewayKey: "pk_live_..."` (prefixo de chave de produção), `dbUser: "admin_m..."` e `smtpUser` como literais versionados.
Impact: Qualquer pessoa com acesso ao repositório tem a chave do gateway de pagamento e a senha do banco. Como já foram commitadas, devem ser consideradas comprometidas.
Recommendation: PB-03 — ler do ambiente em um único módulo `config/settings.js`, sem valor padrão real; `.env.example` com valores fictícios; recomendar rotação das chaves.

### [CRITICAL] Exposição de dados sensíveis em log (AP-04)
File: src/AppManager.js:45
Description: `console.log(\`Processando cartão ${cc} na chave ${config.paymentGatewayKey}\`)` grava o número completo do cartão e a chave do gateway na saída padrão a cada checkout.
Impact: Número de cartão e chave de produção acabam em qualquer agregador de logs (violação de PCI-DSS).
Recommendation: PB-04 — logar apenas os 4 últimos dígitos, nunca a chave; usar logger com nível (PB-16).

### [CRITICAL] Endpoint perigoso sem proteção (AP-05)
File: src/AppManager.js:80-129, 131-137
Description: `GET /api/admin/financial-report` devolve receita por curso e nome de cada aluno com o valor pago, sem nenhuma verificação de identidade. `DELETE /api/users/:id` apaga qualquer usuário a partir de um id enviado por qualquer cliente anônimo.
Impact: Qualquer pessoa na rede lê os dados financeiros da plataforma e apaga contas de alunos.
Recommendation: PB-05 — middleware `requireAdmin` com token vindo de `ADMIN_TOKEN` (header `X-Admin-Token`), comparação em tempo constante e bloqueio quando a variável não estiver definida. Ver "Contract Changes".

### [CRITICAL] Senha com hash fraco / texto puro (AP-06)
File: src/utils.js:17-23; src/AppManager.js:18, 68
Description: `badCrypto` repete os 2 primeiros caracteres do base64 da senha 10.000 vezes e trunca em 10 caracteres — o "hash" é reversível e depende só do começo da senha (ex.: toda senha que começa com "se" gera o mesmo valor). Quando `pwd` não é enviado, usa a senha padrão `"123456"` (linha 68). O seed grava a senha `'123'` em texto puro (linha 18).
Impact: Senhas triviais de recuperar e colisões massivas; usuários criados sem senha ficam com uma senha conhecida.
Recommendation: PB-06 — `crypto.scrypt` com salt aleatório (sem dependência nova). Como o banco é `:memory:` e recriado a cada boot, não há migração; o seed passa a gravar o hash. Usuário criado sem `pwd` recebe uma senha aleatória (o comportamento HTTP não muda: não existe login).

### [HIGH] Validação de entrada ausente derruba o processo (AP-15)
File: src/AppManager.js:29-35, 46
Description: O handler de `POST /api/checkout` só testa presença (`if (!u || !e || !cid || !cc)`). `cc.startsWith("4")` é chamado dentro de um callback do sqlite; se `card` vier como número (`"card": 4111...`), lança `TypeError` fora do alcance do Express. Não há validação de tipo de `c_id`, `usr`, `eml` nem `pwd`.
Impact: Uma única requisição com `card` numérico para um curso existente encerra o servidor inteiro (exceção não capturada) — negação de serviço trivial. Severidade elevada de MEDIUM para HIGH por isso.
Recommendation: PB-13 — validador único do checkout que exige strings não vazias e `c_id` inteiro, respondendo 400 "Bad Request" (mesmo texto atual). Ver "Contract Changes".

### [HIGH] Escrita em múltiplas etapas sem transação (AP-09)
File: src/AppManager.js:50-72, 131-137
Description: O checkout grava em `users` (linha 69), `enrollments` (50), `payments` (54) e `audit_logs` (57) em callbacks encadeados, sem transação. Uma falha em `payments` deixa uma matrícula sem pagamento; o erro de `audit_logs` é ignorado. `DELETE /api/users/:id` apaga o pai e deixa `enrollments` e `payments` órfãos — a própria mensagem de resposta admite isso.
Impact: Matrículas gratuitas em caso de falha parcial; relatório financeiro passa a mostrar alunos "Unknown" depois de uma exclusão.
Recommendation: PB-09 — service de checkout dentro de `BEGIN/COMMIT/ROLLBACK`, serializado por fila (conexão única do sqlite3); exclusão do usuário apagando pagamentos e matrículas na mesma transação.

### [HIGH] Regra de negócio na camada errada (AP-07)
File: src/AppManager.js:28-78, 80-129
Description: O handler do checkout (50 linhas) mistura parsing do body, validação, criação de usuário com hash, decisão de pagamento (`status = cc.startsWith("4") ? "PAID" : "DENIED"`), três inserts e montagem da resposta. O handler do relatório calcula a receita (`courseData.revenue += payment.amount` quando `status === 'PAID'`) e monta a estrutura do relatório.
Impact: Regras de pagamento e de receita só podem ser testadas via HTTP com banco real.
Recommendation: PB-07 — decisão de pagamento em `services/paymentGateway.js`, orquestração em `services/checkoutService.js`, agregação do relatório em `models/reportModel.js`; controllers só validam e respondem.

### [HIGH] Estado global mutável e acoplamento forte (AP-08)
File: src/utils.js:9-15, 25; src/AppManager.js:6-8
Description: `globalCache` é um objeto de módulo, exportado e mutado por `logAndCache` a cada checkout, sem limite nem expiração (e nunca lido). `totalRevenue` é exportado como variável de módulo. O construtor de `AppManager` instancia o próprio banco (`this.db = new sqlite3.Database(':memory:')`), sem forma de injetar outro.
Impact: Vazamento de memória proporcional ao número de usuários; impossível testar com banco falso ou isolado.
Recommendation: PB-08 — conexão criada em `database/connection.js` e injetada nos models pelo composition root; remover `globalCache`/`totalRevenue` (não são lidos em lugar nenhum, ver AP-20).

### [MEDIUM] Tratamento de erro inadequado (AP-14)
File: src/AppManager.js:38, 57-60, 92-93, 104-106, 133-135
Description: Erro de banco na busca do curso vira 404 "Curso não encontrado" (linha 38). O callback do `audit_logs` ignora `err` e responde 200 (57-60). No relatório, `err` é ignorado em três callbacks (92, 104, 106); se a query de matrículas falhar, `enrollments.length` lança `TypeError` e derruba o processo. `DELETE /api/users/:id` ignora `err` e sempre responde sucesso (133-135). Não há handler central.
Impact: Falhas de banco aparecem como sucesso ou como "não encontrado"; um erro de banco no relatório encerra o servidor.
Recommendation: PB-12 — erros de domínio (`NotFoundError`, `ValidationError`), `asyncHandler` e middleware central que preserva o envelope de texto puro e responde 500 genérico.

### [MEDIUM] Queries N+1 (AP-11)
File: src/AppManager.js:83-127
Description: Para cada curso, uma query de `enrollments` (92); para cada matrícula, uma query de `users` (104) e outra de `payments` (106). Com C cursos e M matrículas: 1 + C + 2M queries.
Impact: O relatório cresce linearmente em queries com o número de matrículas.
Recommendation: PB-11 — uma única query com `LEFT JOIN` (courses → enrollments → users/payments) e agrupamento em memória, preservando cursos sem alunos, alunos "Unknown" e a ordem atual.

### [MEDIUM] Callback hell / controle assíncrono manual (AP-17)
File: src/AppManager.js:26, 37-77, 86-122
Description: O checkout aninha cinco níveis de callbacks (course → user → enrollment → payment → audit_log); o relatório sincroniza com contadores manuais (`coursesPending--`, `enrPending--; if (enrPending === 0)`); `const self = this` (linha 26) existe só para sobreviver aos callbacks `function` que precisam de `this.lastID`.
Impact: Fluxo difícil de seguir, fácil de esquecer um `return`, e base dos problemas de AP-09 e AP-14.
Recommendation: PB-14 — wrapper de promises sobre o sqlite3 que preserva `lastID`/`changes`, e `async/await` em todas as camadas.

### [MEDIUM] Configuração insegura (AP-16)
File: src/utils.js:6; src/app.js:12
Description: Porta fixa (`port: 3000`) e `app.listen(config.port, ...)` sem host, o que faz o servidor escutar em todas as interfaces. Caminho do banco (`:memory:`) fixo em `AppManager.js:7`.
Impact: Não é possível mudar porta/host/banco por ambiente; a API (com rotas administrativas abertas) fica exposta na rede por padrão.
Recommendation: PB-03 — `PORT`, `HOST` (padrão `127.0.0.1`) e `DATABASE_PATH` (padrão `:memory:`) lidos em `config/settings.js`.

### [MEDIUM] Código duplicado (AP-12)
File: src/AppManager.js:96-98, 119-121
Description: O bloco de conclusão do relatório (`report.push(courseData); coursesPending--; if (coursesPending === 0) res.json(report);`) aparece duas vezes, uma para cursos sem matrícula e outra ao fim das matrículas.
Impact: Qualquer ajuste na conclusão precisa ser feito em dois pontos; um esquecimento gera resposta dupla ou nenhuma resposta.
Recommendation: PB-14/PB-11 — com a query única, a montagem do relatório vira uma função só.

### [LOW] Código morto e dependências não usadas (AP-20)
File: src/utils.js:2-3, 5, 9-15, 25; src/AppManager.js:2
Description: `config.dbUser`, `config.dbPass` e `config.smtpUser` não são lidos em nenhum ponto. `totalRevenue` é exportado e importado em `AppManager.js:2`, mas nunca usado. `globalCache` só é escrito, nunca lido (o "cache" não serve a nada). Confirmado com `grep -n` em todo o `src/`.
Impact: Ruído e falsa impressão de que existe integração com SMTP, cache e cálculo de receita global.
Recommendation: PB-16 — remover; o log "Salvando no cache" desaparece junto.

### [LOW] Magic numbers e strings (AP-18)
File: src/AppManager.js:46, 48, 108; src/utils.js:19
Description: Regra de aprovação por prefixo mágico (`cc.startsWith("4")`); status `"PAID"`/`"DENIED"` repetidos inline em três pontos; `10000` iterações e corte em `10` no `badCrypto`.
Impact: A regra de aprovação simulada fica escondida dentro do handler; um typo no status passa despercebido.
Recommendation: PB-13 — constantes `PAYMENT_STATUS` e `APPROVED_CARD_PREFIX` em `services/paymentGateway.js`.

### [LOW] Nomenclatura ruim (AP-19)
File: src/AppManager.js:4, 29-33; src/utils.js:17
Description: Variáveis `u`, `e`, `p`, `cid`, `cc` em um handler de 50 linhas; classe `AppManager`, módulo `utils` e função `badCrypto` não descrevem responsabilidade; campos do contrato abreviados (`usr`, `eml`, `pwd`, `c_id` — mantidos por serem contrato).
Impact: Leitura lenta e propensa a erro (`e` é e-mail, não erro).
Recommendation: Renomear internamente (`name`, `email`, `password`, `courseId`, `cardNumber`) mapeando os campos do body no controller.

### [LOW] Log com console.log (AP-21)
File: src/app.js:13; src/utils.js:13
Description: Logs de aplicação sem nível nem contexto (`console.log("Frankenstein LMS rodando...")`, `console.log("[LOG] Salvando no cache: ...")`). O log da linha 45 de `AppManager.js` está em AP-04.
Impact: Impossível filtrar por severidade ou silenciar em produção.
Recommendation: PB-16 — logger mínimo com níveis (`info`/`warn`/`error`), sem dependência nova.

### [LOW] Dependências transitivas deprecated (AP-13)
File: package-lock.json:33, 160, 763, 827, 1074, 1478, 1569, 1718, 2113
Description: `sqlite3@5.1.7` puxa pacotes marcados como `deprecated` no lockfile: `prebuild-install`, `npmlog`, `gauge`, `are-we-there-yet`, `@npmcli/move-file`, `inflight`, `glob@7`, `rimraf@3`, `tar@6`. Nenhuma API deprecated é usada no código da aplicação. Severidade reduzida de MEDIUM para LOW: são dependências de build/instalação (quase todas `optional`), não chamadas em runtime pelo projeto.
Impact: Avisos no `npm install` e pacotes antigos (`glob`, `tar`) com vulnerabilidades conhecidas na cadeia de instalação.
Recommendation: PB-15 — verificar na Fase 3 se há versão do `sqlite3` que elimine essa cadeia sem mudar a API; caso contrário, registrar como pendência.

## Deprecated APIs
| API | File | Since | Modern equivalent |
|---|---|---|---|
| `prebuild-install` (transitiva de sqlite3) — deprecated | package-lock.json:1569 | marcado no registro npm | `prebuildify`/`node-gyp-build` (depende do upstream do sqlite3) |
| `npmlog`, `gauge`, `are-we-there-yet` — deprecated | package-lock.json:1478, 763, 160 | marcado no registro npm | removidos nas versões atuais do node-gyp |
| `@npmcli/move-file` — deprecated | package-lock.json:33 | marcado no registro npm | `@npmcli/fs` |
| `inflight`, `glob@7`, `rimraf@3`, `tar@6` — deprecated | package-lock.json:1074, 827, 1718, 2113 | marcado no registro npm | `lru-cache`, `glob@>=9`, `rimraf@>=4`, `tar@>=7` |

Verificado também no código da aplicação, sem ocorrências: `new Buffer()` (usa `Buffer.from`), `url.parse`, `querystring`, `fs.exists`, `util.isArray`, `crypto.createCipher`, `res.send(status, body)`, `req.param()`, `app.del()`, `body-parser` (usa `express.json()`), `request`, `moment`, `node-uuid`.

## Proposed Structure
```
src/
├── app.js                       composition root (npm start continua: node src/app.js)
├── config/
│   └── settings.js              PORT, HOST, DATABASE_PATH, ADMIN_TOKEN, PAYMENT_GATEWAY_KEY
├── database/
│   ├── connection.js            wrapper async do sqlite3 (run/get/all, lastID/changes, transação serializada)
│   ├── schema.js                CREATE TABLE
│   └── seed.js                  dados iniciais (senha com hash)
├── models/
│   ├── userModel.js
│   ├── courseModel.js
│   ├── enrollmentModel.js
│   ├── paymentModel.js
│   ├── auditLogModel.js
│   └── reportModel.js           query única com LEFT JOIN + agregação do relatório
├── services/
│   ├── checkoutService.js       orquestra usuário → pagamento → matrícula → auditoria em transação
│   └── paymentGateway.js        regra de aprovação simulada, sem log de cartão/chave
├── controllers/
│   ├── checkoutController.js
│   ├── reportController.js
│   └── userController.js
├── routes/
│   └── index.js                 POST /api/checkout, GET /api/admin/financial-report, DELETE /api/users/:id
├── middlewares/
│   ├── asyncHandler.js
│   ├── requireAdmin.js
│   └── errorHandler.js
└── lib/
    ├── errors.js                ValidationError, NotFoundError, PaymentDeniedError...
    ├── logger.js
    └── password.js              scrypt com salt
.env.example
.gitignore                       (inclui .env e node_modules)
```
`src/AppManager.js` e `src/utils.js` serão removidos.

## Contract Changes Requiring Approval
| Endpoint | Before | After | Reason |
|---|---|---|---|
| GET /api/admin/financial-report | 200 com o relatório para qualquer cliente | Sem header `X-Admin-Token` válido: 401 `Não autorizado` (texto puro). Com token: resposta idêntica à atual. Sem `ADMIN_TOKEN` configurado, a rota fica bloqueada | AP-05 (exceção 2) |
| DELETE /api/users/:id | 200 para qualquer cliente | Sem `X-Admin-Token` válido: 401 `Não autorizado`. Com token: mantém o comportamento | AP-05 (exceção 2) |
| DELETE /api/users/:id | Texto `Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco.`; matrículas e pagamentos ficam órfãos (relatório passa a listá-los como `Unknown`) | Texto `Usuário deletado.`; matrículas e pagamentos do usuário são apagados na mesma transação (deixam de aparecer no relatório). Status 200 mantido, inclusive para id inexistente | AP-09 + exceção 5 (mensagem deixou de ser verdadeira) |
| DELETE /api/users/:id | Erro de banco ignorado: 200 com a mensagem de sucesso | Erro de banco: 500 `Erro DB` (mesmo texto já usado no projeto) | AP-14 (sucesso após falha) |
| POST /api/checkout | `card`/`usr`/`eml`/`pwd` não-string ou `c_id` não inteiro: processo cai (`TypeError` não capturado) ou 404/500 | 400 `Bad Request` (mesmo texto da validação atual) | AP-15 (exceção 4) |
| POST /api/checkout | Falha ao gravar `audit_logs` ignorada: 200 com matrícula gravada | Falha em qualquer escrita: rollback completo e 500 com a mensagem da etapa (`Erro Matrícula`/`Erro Pagamento`/`Erro DB`) | AP-09 (transação) |

Sem mudança: rotas, métodos, nomes de campos do body (`usr`, `eml`, `pwd`, `c_id`, `card`), corpo de sucesso `{ "msg": "Sucesso", "enrollment_id": <n> }`, formato do relatório (`course`, `revenue`, `students[].student`, `students[].paid`), demais textos de erro (`Curso não encontrado`, `Pagamento recusado`, `Erro ao criar usuário`).

================================
Total: 19 findings
================================
