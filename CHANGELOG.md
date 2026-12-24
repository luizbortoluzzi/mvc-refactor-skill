# Changelog

Todas as mudanças relevantes deste projeto são registradas aqui.

O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/), e o projeto adota o [Versionamento Semântico](https://semver.org/lang/pt-BR/).

## [Unreleased]

### Added

- Licença MIT, changelog e documento de arquitetura
- Testes que sobem as três APIs e verificam o contrato e as correções de segurança
- Makefile, pre-commit e CI no GitHub Actions

### Changed

- Projeto renomeado de `mba-ia-refactor-projects-skill` para `mvc-refactor-skill`

## [1.0.0] - 2026-12-23

### Added

- Skill `refactor-arch` para o Claude Code, com três fases: análise, auditoria e refatoração
- Catálogo de 21 anti-patterns e playbook com 16 transformações
- Relatórios de auditoria dos três projetos
- `.env.example` nos três projetos

### Changed

- `code-smells-project`, `ecommerce-api-legacy` e `task-manager-api` reestruturados para MVC
- Rotas administrativas do `code-smells-project` e do `ecommerce-api-legacy` exigem o header `X-Admin-Token`
- `ecommerce-api-legacy`: `sqlite3` atualizado para a versão 6, que exige Node.js 20.17 ou superior
- `ecommerce-api-legacy`: excluir um usuário remove também suas matrículas e pagamentos

### Removed

- Código sem uso: `utils/` e `notification_service.py` no `task-manager-api`, cache global no `ecommerce-api-legacy`

### Security

- SQL Injection eliminado com queries parametrizadas
- Senhas com hash forte e fora das respostas da API
- Segredos lidos do ambiente, e não mais do código
- Debug desligado e servidor restrito a `127.0.0.1` por padrão

[Unreleased]: https://github.com/luizbortoluzzi/mvc-refactor-skill/commits/main
[1.0.0]: https://github.com/luizbortoluzzi/mvc-refactor-skill/commit/b3e1370
