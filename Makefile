.PHONY: help install test lint sync-skill clean

PYTHON ?= python3
SKILL := .claude/skills/refactor-arch

help:
	@echo "mvc-refactor-skill - comandos disponíveis:"
	@echo "  make install    - Instala as dependências dos três projetos e as de desenvolvimento"
	@echo "  make test       - Sobe as três APIs e roda os testes"
	@echo "  make lint       - Roda o ruff"
	@echo "  make sync-skill - Copia a skill de code-smells-project para os outros projetos"
	@echo "  make clean      - Remove caches"

# Um ambiente por projeto: as versões do Flask são diferentes.
install:
	$(PYTHON) -m venv .venv && .venv/bin/pip install -q -r requirements-dev.txt
	cd code-smells-project && $(PYTHON) -m venv .venv && .venv/bin/pip install -q -r requirements.txt
	cd task-manager-api && $(PYTHON) -m venv .venv && .venv/bin/pip install -q -r requirements.txt
	cd ecommerce-api-legacy && npm ci

test:
	.venv/bin/pytest

lint:
	.venv/bin/ruff check .

sync-skill:
	for p in ecommerce-api-legacy task-manager-api; do rm -rf $$p/$(SKILL) && cp -r code-smells-project/$(SKILL) $$p/$(SKILL); done

clean:
	rm -rf .pytest_cache .ruff_cache
	find . -name __pycache__ -type d -not -path "*/.venv/*" -not -path "*/node_modules/*" -prune -exec rm -rf {} +
