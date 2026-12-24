# Playbook de refatoração (Fase 3)

Padrões de transformação com antes e depois. Os exemplos alternam Python e JavaScript; aplique o equivalente na stack do projeto.

| ID | Transformação | Resolve |
|---|---|---|
| PB-01 | Dividir God File em camadas | AP-01 |
| PB-02 | Parametrizar queries | AP-02 |
| PB-03 | Extrair configuração | AP-03, AP-16 |
| PB-04 | Serializar por lista de campos permitidos | AP-04, AP-12 |
| PB-05 | Proteger endpoint perigoso | AP-05 |
| PB-06 | Hash forte com migração gradual | AP-06 |
| PB-07 | Tirar regra de negócio da rota | AP-07 |
| PB-08 | Injetar dependências e isolar a conexão | AP-08 |
| PB-09 | Envolver escritas em transação | AP-09 |
| PB-10 | Token assinado | AP-10 |
| PB-11 | Eliminar N+1 | AP-11 |
| PB-12 | Centralizar erros | AP-14 |
| PB-13 | Unificar validação | AP-12, AP-15, AP-18 |
| PB-14 | Callbacks → async/await | AP-17 |
| PB-15 | Substituir APIs deprecated | AP-13 |
| PB-16 | Logger e remoção de código morto | AP-20, AP-21 |

## PB-01: Dividir God File em camadas

Antes:
```javascript
class AppManager {
  constructor() { this.db = new sqlite3.Database(':memory:'); }
  setupRoutes(app) {
    app.get('/courses/:id', (req, res) => {
      this.db.get('SELECT * FROM courses WHERE id = ?', [req.params.id], (err, c) => res.json(c));
    });
  }
}
```
Depois:
```javascript
// models/courseModel.js
class CourseModel {
  constructor(db) { this.db = db; }
  findById(id) { return this.db.get('SELECT * FROM courses WHERE id = ?', [id]); }
}
// controllers/courseController.js
const makeCourseController = ({ courses }) => ({
  async show(req, res) {
    const course = await courses.findById(req.params.id);
    if (!course) throw new NotFoundError('Curso não encontrado');
    res.json(course);
  },
});
// routes/courseRoutes.js
router.get('/courses/:id', asyncHandler(controller.show));
```
Corte por domínio primeiro e por camada depois. Confira cada função antiga em uma lista até todas terem destino.

## PB-02: Parametrizar queries

Antes:
```python
query = "SELECT * FROM produtos WHERE 1=1"
if termo:
    query += " AND nome LIKE '%" + termo + "%'"
cursor.execute(query)
```
Depois:
```python
filtros, params = [], []
if termo:
    filtros.append("nome LIKE ?")
    params.append(f"%{termo}%")
where = f" WHERE {' AND '.join(filtros)}" if filtros else ""
db.execute("SELECT * FROM produtos" + where, params)
```
Só fragmentos constantes entram na string. Nomes de coluna dinâmicos passam por uma lista permitida.

## PB-03: Extrair configuração

Antes:
```python
app.config["SECRET_KEY"] = "segredo-fixo-no-codigo"
app.run(host="0.0.0.0", port=5000, debug=True)
```
Depois:
```python
# config/settings.py
class Settings:
    def __init__(self, env=os.environ):
        self.env = env.get("APP_ENV", "development")
        self.port = int(env.get("PORT", "5000"))
        self.debug = env.get("DEBUG", "false").lower() == "true"
        self.secret_key = env.get("SECRET_KEY") or self._dev_secret()

    def _dev_secret(self):
        if self.env == "production":
            raise RuntimeError("SECRET_KEY é obrigatória em produção")
        logger.warning("SECRET_KEY ausente: usando chave aleatória de desenvolvimento")
        return secrets.token_hex(32)
```
Segredo que já foi commitado está comprometido: recomende a rotação. Não copie o valor antigo para o `.env.example`.

## PB-04: Serializar por lista de campos permitidos

Antes:
```python
def to_dict(self):
    return {"id": self.id, "email": self.email, "password": self.password}
```
Depois:
```python
def to_dict(self):
    return {"id": self.id, "email": self.email}
```
Com SQL direto, um único mapeador por entidade substitui as cópias:
```python
CAMPOS_PUBLICOS = ("id", "nome", "email", "tipo", "criado_em")

def serializar(row):
    return {campo: row[campo] for campo in CAMPOS_PUBLICOS}
```
Aplique o mesmo critério aos logs: nunca registre cartão, senha ou chave.

## PB-05: Proteger endpoint perigoso

Antes:
```python
@app.route("/admin/reset-db", methods=["POST"])
def reset_database(): ...
```
Depois:
```python
def requer_admin(handler):
    @wraps(handler)
    def wrapper(*args, **kwargs):
        esperado = current_app.config["ADMIN_TOKEN"]
        recebido = request.headers.get("X-Admin-Token", "")
        if not esperado or not hmac.compare_digest(recebido.encode(), esperado.encode()):
            raise ForbiddenError("Acesso negado")
        return handler(*args, **kwargs)
    return wrapper
```
O padrão é bloqueado: sem `ADMIN_TOKEN` configurado, ninguém entra. Compare em tempo constante. No Node, `crypto.timingSafeEqual` lança erro com tamanhos diferentes; compare os hashes SHA-256 dos dois valores.

## PB-06: Hash forte com migração gradual

Antes:
```python
self.password = hashlib.md5(pwd.encode()).hexdigest()
```
Depois:
```python
from werkzeug.security import generate_password_hash, check_password_hash

def set_password(self, pwd):
    self.password = generate_password_hash(pwd)

def check_password(self, pwd):
    if self._is_legacy_hash():
        return hmac.compare_digest(self.password, hashlib.md5(pwd.encode()).hexdigest())
    return check_password_hash(self.password, pwd)
```
No login bem-sucedido com formato antigo, regrave com o novo. Para texto puro, migre todas as linhas no boot, em vez de aceitar texto puro na comparação. Se o banco for sempre recriado (`:memory:`), a compatibilidade é desnecessária.

No Node, sem dependência nova:
```javascript
const scrypt = promisify(crypto.scrypt);
async function hashPassword(password) {
  const salt = crypto.randomBytes(16).toString('hex');
  const key = await scrypt(password, salt, 64);
  return `scrypt$${salt}$${key.toString('hex')}`;
}
```

## PB-07: Tirar regra de negócio da rota

Antes:
```python
@task_bp.route('/tasks/stats')
def task_stats():
    overdue = 0
    for t in Task.query.all():
        if t.due_date and t.due_date < datetime.utcnow() and t.status not in ('done', 'cancelled'):
            overdue += 1
    return jsonify({'overdue': overdue}), 200
```
Depois:
```python
# models/task.py: a regra pertence à entidade
@classmethod
def overdue_filter(cls):
    return and_(cls.due_date < utcnow(), cls.status.not_in(CLOSED_STATUSES))
# controllers/task_controller.py: o fluxo
def stats():
    return {'overdue': Task.count(Task.overdue_filter())}
# routes/task_routes.py: só HTTP
@task_bp.get('/tasks/stats')
def task_stats():
    return jsonify(task_controller.stats()), 200
```

## PB-08: Injetar dependências e isolar a conexão

Antes:
```python
db_connection = None
def get_db():
    global db_connection
    if db_connection is None:
        db_connection = sqlite3.connect("loja.db", check_same_thread=False)
    return db_connection
```
Depois:
```python
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE_PATH"])
        g.db.row_factory = sqlite3.Row
    return g.db

def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def init_app(app):
    app.teardown_appcontext(close_db)
```
Schema e seed saem do `get_db` e vão para uma função de inicialização chamada no boot. Em classes, receba a dependência no construtor.

## PB-09: Envolver escritas em transação

Antes:
```python
cursor.execute("INSERT INTO pedidos ...")
for item in itens:
    cursor.execute("UPDATE produtos SET estoque = estoque - ...")
db.commit()
```
Depois:
```python
with db:  # commit no sucesso, rollback na exceção
    pedido_id = db.execute("INSERT INTO pedidos (...) VALUES (?, ?)", (...)).lastrowid
    for item in itens:
        cur = db.execute(
            "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
            (item.quantidade, item.produto_id, item.quantidade),
        )
        if cur.rowcount == 0:
            raise EstoqueInsuficienteError(item.produto_id)
```
O `UPDATE` condicional evita vender o mesmo estoque duas vezes. Em drivers assíncronos com **uma única conexão compartilhada**, dois requests podem intercalar comandos dentro da mesma transação: serialize as transações com uma fila ou use uma conexão por transação.

## PB-10: Token assinado

Antes:
```python
'token': 'fake-jwt-token-' + str(user.id)
```
Depois:
```python
from itsdangerous import URLSafeTimedSerializer  # já vem com o Flask
token = URLSafeTimedSerializer(secret_key, salt="auth").dumps({"user_id": user.id})
```
Trocar a emissão não significa que os endpoints verificam o token. Deixe isso claro em "Remaining Issues".

## PB-11: Eliminar N+1

Antes:
```python
for t in Task.query.all():
    user = User.query.get(t.user_id)
```
Depois:
```python
db.session.scalars(select(Task).options(joinedload(Task.user), joinedload(Task.category)))
```
Com SQL direto, use `JOIN` e agrupe em memória. Preserve os registros que o laço original mostrava mesmo sem correspondência (`LEFT JOIN`):
```sql
SELECT p.id, i.produto_id, COALESCE(pr.nome, 'Desconhecido') AS produto_nome
FROM pedidos p
LEFT JOIN itens_pedido i ON i.pedido_id = p.id
LEFT JOIN produtos pr ON pr.id = i.produto_id
ORDER BY p.id, i.id
```
Contagens em laço viram um `GROUP BY`.

## PB-12: Centralizar erros

Antes:
```python
def listar():
    try:
        ...
    except Exception as e:
        return jsonify({"erro": str(e)}), 500
```
Depois:
```python
def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(exc):
        return jsonify({"erro": exc.message}), STATUS_POR_ERRO[type(exc)]

    @app.errorhandler(Exception)
    def handle_unexpected(exc):
        if isinstance(exc, HTTPException):
            return exc  # preserva 404/405 do framework
        logger.exception("Erro não tratado")
        return jsonify({"erro": "Erro interno"}), 500
```
No Express 4, promises rejeitadas não chegam ao middleware de erro sozinhas; use um wrapper:
```javascript
const asyncHandler = (fn) => (req, res, next) => Promise.resolve(fn(req, res, next)).catch(next);
```

## PB-13: Unificar validação

Antes: as mesmas verificações copiadas no create e no update, com listas inline.

Depois:
```python
CATEGORIAS_VALIDAS = ("informatica", "moveis", "vestuario")

def validar_produto(dados):
    if not dados:
        raise ValidationError("Dados inválidos")
    for campo, rotulo in (("nome", "Nome"), ("preco", "Preço")):
        if campo not in dados:
            raise ValidationError(f"{rotulo} é obrigatório")
    if not isinstance(dados["preco"], (int, float)) or isinstance(dados["preco"], bool):
        raise ValidationError("Preço deve ser numérico")
```
Preserve a **ordem** das verificações e o texto das mensagens: quando há dois erros na mesma entrada, a ordem define a resposta. Se create e update tinham regras diferentes, parametrize a diferença em vez de unificá-la em silêncio.

## PB-14: Callbacks → async/await

Antes:
```javascript
db.all('SELECT * FROM courses', [], (err, courses) => {
  let pending = courses.length;
  courses.forEach((c) => db.all('...', [c.id], (err, rows) => {
    if (--pending === 0) res.json(report);
  }));
});
```
Depois:
```javascript
const rows = await db.all('SELECT ... FROM courses c LEFT JOIN enrollments e ON e.course_id = c.id');
res.json(buildReport(rows));
```
Ao embrulhar um driver de callbacks em promises, preserve o que ele entrega por `this` (`lastID`, `changes`).

## PB-15: Substituir APIs deprecated

Antes:
```python
created_at = db.Column(db.DateTime, default=datetime.utcnow)
user = User.query.get(user_id)
```
Depois:
```python
def utcnow():
    """UTC sem tzinfo: mantém o formato já gravado no banco e devolvido pela API."""
    return datetime.now(timezone.utc).replace(tzinfo=None)

created_at = db.Column(db.DateTime, default=utcnow)
user = db.session.get(User, user_id)
```
Trocar `utcnow()` por um datetime com fuso muda a string serializada (`+00:00`) e quebra comparações com valores antigos do banco. Decida de forma explícita.

## PB-16: Logger e remoção de código morto

Antes:
```python
import os, sys, json
print("ERRO: " + str(e))
```
Depois:
```python
logger = logging.getLogger(__name__)
logger.error("Falha ao criar produto", exc_info=True)
```
Antes de apagar, busque o nome em todo o projeto. Código morto com intenção clara (um serviço de notificação nunca chamado) não deve ser ativado durante a refatoração: isso muda o comportamento. Remova ou mantenha, e registre a decisão.
