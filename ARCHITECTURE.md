# Arquitetura

Como a skill `refactor-arch` funciona e que estrutura ela produz. Para os resultados em cada projeto, veja o [README](README.md).

## Fluxo da skill

```mermaid
flowchart TB
    A["/refactor-arch"] --> B[Fase 1: análise da stack e da arquitetura]
    B --> C[Fase 2: auditoria contra o catálogo]
    C --> D[Relatório em reports/]
    D --> E{Usuário confirma?}
    E -- não --> F[Fim, sem alterar o código]
    E -- sim --> G[Fase 3: grava as respostas da API original]
    G --> H[Refatora para MVC]
    H --> I[Compara as respostas e repassa o catálogo]
    I -- regressão --> H
    I -- ok --> J[Resumo com pendências]
```

## Arquivos da skill

| Arquivo | Fase | Responsabilidade |
|---|---|---|
| `SKILL.md` | todas | Fluxo, regras gerais e formato das saídas |
| `01-project-analysis.md` | 1 | Detecção de linguagem, framework, banco e arquitetura |
| `02-anti-patterns-catalog.md` | 2 | Sinais de detecção e severidade |
| `03-report-template.md` | 2 | Formato do relatório |
| `04-mvc-guidelines.md` | 3 | Papel de cada camada e exceções ao contrato HTTP |
| `05-refactoring-playbook.md` | 3 | Transformações com antes e depois |
| `06-validation.md` | 3 | Baseline, comparação e limpeza |

A pasta existe em cópias idênticas nos três projetos, porque o Claude Code carrega skills a partir do diretório em que é executado. Um teste garante que as cópias não divirjam.

## Estrutura produzida

```mermaid
flowchart LR
    E[entry point] --> R[routes]
    R --> C[controllers]
    C --> S[services]
    C --> M[models]
    S --> M
    M --> D[(database)]
    X[middlewares] -.-> R
```

| Camada | Responsabilidade |
|---|---|
| Routes | Mapear método e path, converter o resultado em resposta HTTP |
| Controllers | Validar a entrada e conduzir o caso de uso |
| Services | Regras que envolvem várias entidades ou sistemas externos |
| Models | Acesso a dados e regras da entidade |
| Middlewares | Tratamento central de erros e autorização |
| Config | Único ponto que lê variáveis de ambiente |

## Decisões principais

1. **O contrato HTTP não muda sem aprovação.** As exceções de segurança aparecem no relatório antes da confirmação.
2. **A confirmação é obrigatória.** A Fase 2 encerra o turno, e o pedido inicial não vale como resposta.
3. **A validação compara respostas.** Subir sem erro não prova que o comportamento se manteve.
4. **O conhecimento fica fora do fluxo.** Cada referência é lida só na fase que precisa dela.
5. **A estrutura se adapta ao projeto.** Pastas que já funcionam são mantidas.
