# Catálogo de anti-patterns (Fase 2)

## Severidades

| Nível | Critério |
|---|---|
| **CRITICAL** | Expõe dados ou permite invasão, impede o funcionamento correto ou ignora por completo a separação de responsabilidades |
| **HIGH** | Violação forte de MVC/SOLID que dificulta manutenção e testes, ou risco sério de integridade |
| **MEDIUM** | Duplicação, padronização, validação ausente, gargalo moderado de performance |
| **LOW** | Legibilidade, nomenclatura, magic numbers, código morto |

A severidade indicada é o padrão. Ajuste um nível se o contexto justificar e explique no finding.

## Índice

| ID | Anti-pattern | Severidade |
|---|---|---|
| AP-01 | God Class / God File | CRITICAL |
| AP-02 | Injeção (SQL, comando) | CRITICAL |
| AP-03 | Credenciais hardcoded | CRITICAL |
| AP-04 | Exposição de dados sensíveis | CRITICAL |
| AP-05 | Endpoint perigoso sem proteção | CRITICAL |
| AP-06 | Senha em texto puro ou com hash fraco | CRITICAL |
| AP-07 | Regra de negócio na camada errada | HIGH |
| AP-08 | Estado global mutável e acoplamento forte | HIGH |
| AP-09 | Escrita em múltiplas etapas sem transação | HIGH |
| AP-10 | Autenticação falsa ou ausente | HIGH |
| AP-11 | Queries N+1 | MEDIUM |
| AP-12 | Código duplicado | MEDIUM |
| AP-13 | APIs deprecated | MEDIUM |
| AP-14 | Tratamento de erro inadequado | MEDIUM |
| AP-15 | Validação de entrada ausente ou inconsistente | MEDIUM |
| AP-16 | Configuração insegura | MEDIUM |
| AP-17 | Callback hell / controle assíncrono manual | MEDIUM |
| AP-18 | Magic numbers e strings | LOW |
| AP-19 | Nomenclatura ruim | LOW |
| AP-20 | Código morto e dependências não usadas | LOW |
| AP-21 | Log com `print`/`console.log` | LOW |

---

## CRITICAL

### AP-01: God Class / God File
**Sinais**
- Um arquivo ou classe acumula três ou mais destas responsabilidades: conexão/schema, SQL, regra de negócio, roteamento, serialização, integração externa.
- Um único módulo atende três ou mais domínios (produtos, usuários, pedidos).
- Um método registra rotas e executa queries.

**Não é:** um arquivo longo com uma única responsabilidade.

### AP-02: Injeção
**Sinais**
- SQL montado com concatenação, f-string, `%`, `.format` ou template literal contendo variável: `"... WHERE id = " + str(id)`, `` `... '${email}'` ``.
- Entrada do usuário em `eval`, `exec`, `os.system`, `child_process.exec`.

**Não é:** query com placeholder (`?`, `%s`, `:nome`, `$1`) e parâmetros separados.
**Busca:** procure `execute(`, `query(`, `.run(`, `.raw(` e verifique como a string é formada, inclusive quando é montada em etapas (`query += ...`).

### AP-03: Credenciais hardcoded
**Sinais**
- Literal atribuído a nomes como `SECRET`, `KEY`, `TOKEN`, `PASS`, `senha`, `api_key`.
- Prefixos de chaves reais: `pk_live_`, `sk_`, `AKIA`, `ghp_`.
- Segredo como valor padrão: `os.getenv("SECRET_KEY", "minha-chave")`.

**Caso especial:** senhas de usuários fictícios em seed de desenvolvimento não são finding por si só, mas são se o seed roda automaticamente em qualquer ambiente.

### AP-04: Exposição de dados sensíveis
**Sinais**
- Senha ou hash em resposta: `to_dict()` com `password`, `SELECT *` serializado por inteiro.
- Segredo ou caminho interno em endpoint de diagnóstico (`/health`, `/debug`).
- Cartão, senha, token ou chave em log.

### AP-05: Endpoint perigoso sem proteção
**Sinais**
- Rota que executa SQL ou código enviado pelo cliente.
- Rota que apaga ou reinicia o banco, ou expõe dados financeiros, sem verificar identidade.
- Path com `admin`, `debug` ou `internal` sem middleware de autorização.

### AP-06: Senha em texto puro ou com hash fraco
**Sinais**
- Senha gravada como recebida, ou comparada dentro do `WHERE`.
- MD5, SHA-1 ou SHA-256 puro, sem salt.
- Função caseira: base64, laço de concatenação, truncamento.
- Senha padrão quando o campo não é enviado: `pwd || "123456"`.

---

## HIGH

### AP-07: Regra de negócio na camada errada
**Sinais**
- Handler de rota que calcula totais, descontos, estatísticas ou atraso.
- Handler com mais de cerca de 30 linhas que mistura parsing, validação, query e montagem de resposta.
- Model que decide faixas de desconto ou envia notificação.
- Controller que executa SQL.

### AP-08: Estado global mutável e acoplamento forte
**Sinais**
- `global x`, variável de módulo reatribuída, objeto exportado e mutado por outros módulos.
- Conexão única compartilhada entre threads (`check_same_thread=False`).
- Cache em memória sem limite nem expiração.
- Classe que instancia as próprias dependências (`this.db = new Database()`), sem forma de substituí-las em teste.

### AP-09: Escrita em múltiplas etapas sem transação
**Sinais**
- Vários `INSERT`/`UPDATE` relacionados sem transação ou rollback.
- `return` ou exceção entre escritas, deixando estado parcial.
- Verificar e depois alterar (estoque, saldo) sem atomicidade.
- `DELETE` de um pai que deixa filhos órfãos.

### AP-10: Autenticação falsa ou ausente
**Sinais**
- Token previsível: `'fake-jwt-token-' + id`.
- Login que devolve sucesso, mas nenhum endpoint verifica a sessão.
- Cliente define o próprio papel (`role: admin`) no cadastro.

---

## MEDIUM

### AP-11: Queries N+1
**Sinais**
- Query dentro de laço sobre o resultado de outra query, inclusive em callbacks e `forEach`.
- Relacionamento lazy acessado no laço: `len(u.tasks)`.
- `COUNT` por categoria em um laço.
- Carregar a tabela inteira para contar ou filtrar em memória.

### AP-12: Código duplicado
**Sinais**
- A mesma conversão linha → dicionário em várias funções.
- A mesma validação no create e no update.
- A mesma regra reimplementada quando já existe um helper ou método para ela.
- A mesma lista de valores válidos em vários pontos.

### AP-13: APIs deprecated
Verifique **sempre**. Compare com a versão instalada ou declarada.

| Stack | Deprecated | Desde | Equivalente moderno |
|---|---|---|---|
| Python | `datetime.utcnow()`, `utcfromtimestamp()` | 3.12 | `datetime.now(timezone.utc)` |
| Python | `imp`, `distutils`, `pkg_resources` | 3.12 (os dois primeiros foram removidos) | `importlib`, `setuptools`/`packaging` |
| Python | `asyncio.get_event_loop()` fora de loop | 3.10 | `asyncio.run()` |
| SQLAlchemy | `Model.query.get(id)` | 2.0 (legacy) | `db.session.get(Model, id)` |
| SQLAlchemy | `Model.query.filter_by(...)`, `session.query()` | 2.0 (legacy) | `db.session.execute(select(Model)...)` |
| Flask | `@app.before_first_request`, `FLASK_ENV`, `flask.json.JSONEncoder` | 2.2 (removidos na 2.3) | factory, `FLASK_DEBUG`, `app.json` |
| Flask | `flask.__version__` | 3.0 | `importlib.metadata.version("flask")` |
| Node.js | `new Buffer()` | 6 | `Buffer.from()` |
| Node.js | `url.parse()`, `querystring` | 11 (legacy) | `new URL()`, `URLSearchParams` |
| Node.js | `fs.exists()`, `util.isArray()` | 1.0 e 4.0 | `fs.existsSync()`/`fs.access()`, `Array.isArray()` |
| Node.js | `crypto.createCipher()` | 10 (removido na 22) | `crypto.createCipheriv()` |
| Express | `res.send(status, body)`, `req.param()`, `app.del()` | 4 (removidos na 5) | `res.status(s).send(b)`, `req.params`/`query`/`body`, `app.delete()` |
| Express | pacote `body-parser` | 4.16 | `express.json()` |
| npm | `request`, `moment`, `node-uuid` | depreciados ou em manutenção | `fetch`, `date-fns`/`Intl`, `crypto.randomUUID()` |

A tabela não é exaustiva. Para dependências fora dela:
- Node: `npm view <pacote> deprecated`, e o campo `deprecated` no `package-lock.json`.
- Python: `python -W error::DeprecationWarning` em um ambiente temporário (só na Fase 3).
- Outras stacks: o changelog oficial da versão em uso.

Diferencie no relatório **deprecated** (será removida), **legacy** (funciona, mas não é recomendada) e **removida** (já não funciona). Não chame de deprecated algo que você não conseguiu confirmar.

### AP-14: Tratamento de erro inadequado
**Sinais**
- `except:` sem tipo, `catch` vazio, callback que ignora `err`.
- `str(e)` ou stack trace devolvido ao cliente.
- O mesmo `try/except` copiado em todos os handlers em vez de um handler central.
- Sucesso devolvido depois de uma falha.

### AP-15: Validação de entrada ausente ou inconsistente
**Sinais**
- `data['campo']` sem verificar se o corpo existe.
- Conversão sem tratamento: `int(request.args[...])`, que gera 500 em vez de 400.
- Tipo não verificado antes de comparar (`preco < 0` com string).
- Regra aplicada no create, mas não no update.

### AP-16: Configuração insegura
**Sinais**
- `debug=True` fixo no código, bind em `0.0.0.0` por padrão.
- CORS liberado para qualquer origem sem decisão explícita.
- Porta, URL ou caminho do banco fixos.

**Ajuste:** suba para HIGH se o modo debug expõe um console interativo na rede (Werkzeug com `0.0.0.0`).

### AP-17: Callback hell / controle assíncrono manual
**Sinais**
- Três ou mais níveis de callbacks aninhados.
- Contadores manuais (`pending--; if (pending === 0)`) para sincronizar operações.
- `const self = this` para sobreviver a callbacks.

---

## LOW

### AP-18: Magic numbers e strings
**Sinais:** números de negócio soltos (`> 10000`, `* 0.1`, `<= 2`), listas de status repetidas inline, prefixo mágico (`startsWith("4")`).

### AP-19: Nomenclatura ruim
**Sinais:** `u`, `e`, `p`, `cc`, `cid` fora de laços curtos; nome que sombreia builtin (`id`, `type`); nome que não descreve (`AppManager`, `utils`, `data2`); idiomas misturados.

### AP-20: Código morto e dependências não usadas
**Sinais:** import nunca usado, função sem chamada, constante definida e ignorada, dependência no manifesto sem import, serviço nunca instanciado. Confirme com busca em todo o projeto.

### AP-21: Log com `print`/`console.log`
**Sinais:** `print`/`console.log` como log de aplicação, sem nível nem contexto. Se o conteúdo for sensível, é AP-04.
