# Análise de projeto (Fase 1)

## 1. Linguagem e framework

O manifesto de dependências é a fonte primária; os imports do código confirmam.

| Manifesto | Linguagem | Frameworks comuns e sinal no código |
|---|---|---|
| `requirements.txt`, `pyproject.toml`, `Pipfile` | Python | Flask (`Flask(__name__)`), Django (`manage.py`), FastAPI (`FastAPI()`) |
| `package.json` | JavaScript/TypeScript | Express (`express()`), NestJS (`@Module`), Fastify, Koa |
| `pom.xml`, `build.gradle` | Java/Kotlin | Spring (`@RestController`, `@SpringBootApplication`) |
| `go.mod` | Go | Gin (`gin.Default()`), Echo, `net/http` |
| `composer.json` | PHP | Laravel (`artisan`), Symfony |
| `Gemfile` | Ruby | Rails (`config/routes.rb`), Sinatra |
| `*.csproj` | C# | ASP.NET (`WebApplication.CreateBuilder`) |

- Versão: use a do lockfile, se existir; senão, a declarada no manifesto.
- Sem manifesto: decida pela extensão predominante e pelos imports, e diga que a versão é desconhecida.
- Dependência declarada e nunca importada também é informação: anote para a Fase 2.

## 2. Arquivos analisados

Conte apenas código-fonte escrito para o projeto, incluindo scripts de seed e `__init__` com conteúdo. **Exclua** dependências instaladas (`node_modules`, `.venv`, `vendor`), builds, caches, lockfiles, documentação, `.git` e `.claude`.

Obtenha os números por comando (`find ... | xargs wc -l`), não por estimativa.

## 3. Banco de dados

| Sinal | Interpretação |
|---|---|
| `sqlite3.connect`, `new sqlite3.Database` | SQLite por driver direto; verifique se é arquivo ou `:memory:` |
| `psycopg`, `pg`, `mysql2`, `pymongo`, `mongoose` | PostgreSQL, MySQL ou MongoDB |
| `SQLAlchemy`, `db.Model`, `sequelize`, `prisma`, `typeorm`, `@Entity`, `gorm` | ORM; as tabelas vêm das classes ou do schema |
| `CREATE TABLE`, migrations | Fonte das tabelas quando não há ORM |

Liste as tabelas e as relações entre elas, mesmo quando não houver chave estrangeira declarada.

## 4. Domínio

Deduza pelas entidades, rotas e textos de mensagem, não pelo nome da pasta. Descreva em uma frase curta: "API de E-commerce (produtos, pedidos, usuários)".

## 5. Arquitetura atual

Para cada arquivo, marque quais responsabilidades ele tem:

`config` · `conexão/schema` · `acesso a dados` · `regra de negócio` · `controle de fluxo HTTP` · `roteamento` · `serialização` · `efeitos externos (email, pagamento)`

Classifique o conjunto:

| Classificação | Critério |
|---|---|
| Monolítica | Um ou poucos arquivos acumulam três ou mais responsabilidades |
| Camadas nominais | Os arquivos têm nome de camada, mas as responsabilidades vazam entre eles |
| Parcialmente em camadas | Há pastas por camada, com vazamentos localizados (por exemplo, regra de negócio nas rotas) |
| MVC | Cada camada tem uma responsabilidade e as dependências seguem uma só direção |

O nome do arquivo não prova nada: um `models.py` com cálculo de desconto e SQL de quatro domínios não é uma camada de model bem definida.

## 6. Inventário de endpoints

Liste todos: método, path, handler, `arquivo:linha`. Inclua os registrados por função (`add_url_rule`), decorator, router, blueprint ou diretamente no entry point. Esse inventário é a base da validação da Fase 3, e um endpoint esquecido aqui é um endpoint que pode quebrar sem ninguém perceber.
