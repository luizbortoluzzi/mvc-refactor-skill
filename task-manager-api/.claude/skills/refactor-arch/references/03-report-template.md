# Template do relatório (Fase 2)

Copie a estrutura abaixo. Os títulos ficam em inglês, como no template; as descrições, no idioma do projeto.

```markdown
================================
ARCHITECTURE AUDIT REPORT
================================
Project: <nome do diretório>
Stack:   <linguagem> + <framework>
Files:   <N> analyzed | ~<L> lines of code
Date:    <AAAA-MM-DD>

## Summary
CRITICAL: <n> | HIGH: <n> | MEDIUM: <n> | LOW: <n>

## Findings

### [CRITICAL] <Nome do anti-pattern> (<ID do catálogo>)
File: <caminho/arquivo.ext>:<início>-<fim>
Description: <o que o código faz de errado, com nomes de funções e variáveis reais>
Impact: <consequência concreta neste projeto>
Recommendation: <ação específica e o padrão do playbook, ex.: PB-02>

### [HIGH] ...

## Deprecated APIs
| API | File | Since | Modern equivalent |
|---|---|---|---|
| <api> | <arquivo:linhas> | <versão> | <substituto> |

## Proposed Structure
<árvore de diretórios que a Fase 3 vai criar>

## Contract Changes Requiring Approval
| Endpoint | Before | After | Reason |
|---|---|---|---|
| <método path> | <hoje> | <depois> | <finding> |

================================
Total: <n> findings
================================
```

## Regras de preenchimento

- **Ordem:** CRITICAL → HIGH → MEDIUM → LOW. Dentro da mesma severidade, o de maior impacto primeiro.
- **Localização:** caminho relativo à raiz do projeto e linhas exatas. Várias ocorrências do mesmo problema formam **um** finding com todas as localizações: `models.py:28, 47-50, 57-61`.
- **Contagem:** o Summary e o Total precisam bater com os findings listados. Conte antes de salvar.
- **Description** cita o código real. "Código mal organizado" não serve; "`criar_pedido` (models.py:133) valida estoque, calcula total e grava em três tabelas" serve.
- **Impact** descreve o que acontece neste projeto, não a definição do anti-pattern.
- **Segredos:** mostre só o começo do valor (`"minha-ch..."`). O relatório vai para o repositório.
- **Deprecated APIs:** a seção é obrigatória. Se não houver nenhuma, escreva "None detected" e o que foi verificado. As APIs encontradas também contam como um finding (AP-13).
- **Contract Changes:** a seção é obrigatória. Se não houver, escreva "None".
- Não invente findings para aumentar a lista e não omita os que não pretende corrigir.
