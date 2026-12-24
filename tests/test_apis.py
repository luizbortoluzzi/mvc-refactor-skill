"""Sobe cada API em uma porta livre, com banco temporário, e verifica o contrato por HTTP."""
import filecmp
import json
import os
import socket
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SKILL = Path(".claude/skills/refactor-arch")
ADMIN = {"X-Admin-Token": "token-de-teste"}
BOOT_TIMEOUT = 20


class Api:
    def __init__(self, base_url):
        self.base_url = base_url

    def __call__(self, method, path, body=None, headers=None):
        """Devolve (status, corpo). O corpo é JSON quando possível, senão texto."""
        headers = dict(headers or {})
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(self.base_url + path, method=method, data=data, headers=headers)
        try:
            response = urllib.request.urlopen(request, timeout=10)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            text = response.read().decode()
        try:
            return response.status, json.loads(text)
        except ValueError:
            return response.status, text


def serve(project, command, tmp_path, env):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    log_path = tmp_path / "server.log"
    env = {**os.environ, "HOST": "127.0.0.1", "PORT": str(port), **env}
    with log_path.open("w") as log:
        process = subprocess.Popen(command, cwd=ROOT / project, env=env, stdout=log, stderr=log)
    try:
        deadline = time.monotonic() + BOOT_TIMEOUT
        while True:
            try:
                socket.create_connection(("127.0.0.1", port), timeout=1).close()
                break
            except OSError:
                if process.poll() is not None or time.monotonic() > deadline:
                    pytest.fail(f"{project} não subiu:\n{log_path.read_text()}")
                time.sleep(0.1)
        yield Api(f"http://127.0.0.1:{port}")
    finally:
        process.terminate()
        process.wait(timeout=10)


@pytest.fixture
def loja(tmp_path):
    env = {"DATABASE_PATH": str(tmp_path / "loja.db"), "ADMIN_TOKEN": ADMIN["X-Admin-Token"]}
    yield from serve("code-smells-project", [".venv/bin/python", "app.py"], tmp_path, env)


@pytest.fixture
def lms(tmp_path):
    env = {"DATABASE_PATH": ":memory:", "ADMIN_TOKEN": ADMIN["X-Admin-Token"]}
    yield from serve("ecommerce-api-legacy", ["node", "src/app.js"], tmp_path, env)


@pytest.fixture
def tasks(tmp_path):
    env = {"DATABASE_URL": f"sqlite:///{tmp_path / 'tasks.db'}"}
    python = ".venv/bin/python"
    subprocess.run([python, "seed.py"], cwd=ROOT / "task-manager-api", env={**os.environ, **env},
                   check=True, capture_output=True)
    yield from serve("task-manager-api", [python, "app.py"], tmp_path, env)


# --- skill ---------------------------------------------------------------


@pytest.mark.parametrize("project", ["ecommerce-api-legacy", "task-manager-api"])
def test_copias_da_skill_sao_identicas(project):
    source, copy = ROOT / "code-smells-project" / SKILL, ROOT / project / SKILL
    files = sorted(p.relative_to(source) for p in source.rglob("*") if p.is_file())
    assert files == sorted(p.relative_to(copy) for p in copy.rglob("*") if p.is_file())
    assert all(filecmp.cmp(source / f, copy / f, shallow=False) for f in files), "rode `make sync-skill`"


# --- code-smells-project -------------------------------------------------


def test_loja_rotas_de_leitura(loja):
    for path in ("/", "/health", "/produtos", "/produtos/1", "/produtos/busca?q=Gamer",
                 "/usuarios", "/usuarios/1", "/pedidos", "/pedidos/usuario/1", "/relatorios/vendas"):
        assert loja("GET", path)[0] == 200, path


def test_loja_pedido_baixa_estoque(loja):
    pedido = {"usuario_id": 2, "itens": [{"produto_id": 1, "quantidade": 2}]}
    assert loja("POST", "/pedidos", pedido)[0] == 201
    assert loja("GET", "/produtos/1")[1]["dados"]["estoque"] == 8
    pedido["itens"][0]["quantidade"] = 999
    assert loja("POST", "/pedidos", pedido)[0] == 400


def test_loja_seguranca(loja):
    assert loja("POST", "/login", {"email": "admin@loja.com", "senha": "admin123"})[0] == 200
    assert loja("POST", "/login", {"email": "admin@loja.com' --", "senha": "x"})[0] == 401
    assert all("senha" not in usuario for usuario in loja("GET", "/usuarios")[1]["dados"])
    assert "secret_key" not in loja("GET", "/health")[1]


def test_loja_admin_exige_token(loja):
    consulta = {"sql": "SELECT COUNT(*) AS total FROM produtos"}
    assert loja("POST", "/admin/reset-db")[0] == 403
    assert loja("POST", "/admin/query", consulta)[0] == 403
    assert loja("POST", "/admin/query", consulta, ADMIN)[1]["dados"] == [{"total": 10}]


# --- ecommerce-api-legacy ------------------------------------------------

CHECKOUT = {"usr": "Ana", "eml": "ana@example.com", "pwd": "segredo", "c_id": 2, "card": "4111222233334444"}


def test_lms_checkout(lms):
    assert lms("POST", "/api/checkout", CHECKOUT) == (200, {"msg": "Sucesso", "enrollment_id": 2})
    assert lms("POST", "/api/checkout", {**CHECKOUT, "card": "5111"}) == (400, "Pagamento recusado")
    assert lms("POST", "/api/checkout", {**CHECKOUT, "c_id": 99})[0] == 404
    assert lms("POST", "/api/checkout", {**CHECKOUT, "card": 4111}) == (400, "Bad Request")


def test_lms_admin_exige_token(lms):
    assert lms("GET", "/api/admin/financial-report")[0] == 401
    assert lms("DELETE", "/api/users/1")[0] == 401


def test_lms_excluir_usuario_nao_deixa_orfaos(lms):
    antes = lms("GET", "/api/admin/financial-report", headers=ADMIN)[1]
    assert antes[0]["students"] == [{"student": "Leonan", "paid": 997}]
    assert lms("DELETE", "/api/users/1", headers=ADMIN)[0] == 200
    depois = lms("GET", "/api/admin/financial-report", headers=ADMIN)[1]
    assert depois[0] == {"course": "Clean Architecture", "revenue": 0, "students": []}


# --- task-manager-api ----------------------------------------------------


def test_tasks_rotas_de_leitura(tasks):
    for path in ("/", "/health", "/tasks", "/tasks/1", "/tasks/search?q=bug", "/tasks/stats", "/users",
                 "/users/1", "/users/1/tasks", "/reports/summary", "/reports/user/1", "/categories"):
        assert tasks("GET", path)[0] == 200, path


def test_tasks_ciclo_de_vida(tasks):
    status, task = tasks("POST", "/tasks", {"title": "Nova task", "due_date": "2020-01-01"})
    assert status == 201
    path = f"/tasks/{task['id']}"
    assert tasks("GET", path)[1]["overdue"] is True
    assert tasks("PUT", path, {"status": "done"})[1]["status"] == "done"
    assert tasks("GET", path)[1]["overdue"] is False
    assert tasks("DELETE", path)[0] == 200
    assert tasks("GET", path)[0] == 404


def test_tasks_validacao(tasks):
    assert tasks("POST", "/tasks", {"title": "ab"})[0] == 400
    assert tasks("GET", "/tasks/search?priority=abc")[0] == 400


def test_tasks_seguranca(tasks):
    status, login = tasks("POST", "/login", {"email": "joao@email.com", "password": "1234"})
    assert status == 200
    assert not login["token"].startswith("fake-jwt-token")
    assert "password" not in login["user"]
    assert "password" not in tasks("GET", "/users/1")[1]
