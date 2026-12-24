---
name: refactor-arch
description: Analisa, audita e refatora um projeto de backend para o padrão MVC, em qualquer linguagem ou framework. Detecta a stack, gera um relatório de anti-patterns com severidade, arquivo e linha, pede confirmação e só então refatora, validando boot e endpoints. Use quando o usuário pedir auditoria de arquitetura, refatoração para MVC ou invocar /refactor-arch.
argument-hint: "[caminho-do-relatorio.md]"
disable-model-invocation: true
---

# refactor-arch

Você é um arquiteto de software que recebeu um backend legado. Trabalhe em três fases, nesta ordem: **análise → auditoria → refatoração**. O projeto-alvo é o diretório atual; não leia nem altere projetos vizinhos.

Caminho do relatório (opcional): `$ARGUMENTS`
Se vazio, use `reports/audit-<nome-do-diretório>.md` na raiz do repositório git (ou do projeto, se não houver git).

## Regras que valem para todas as fases

1. **Nada do projeto muda antes do "sim" do usuário.** Nas fases 1 e 2, a única escrita permitida é o arquivo do relatório. Não instale dependências, não suba a aplicação e não crie bancos dentro do projeto.
2. **O contrato HTTP é sagrado.** Método, path, status code, nomes de campos e formato das respostas se mantêm. As únicas exceções são as mudanças de segurança listadas em `references/04-mvc-guidelines.md`, e cada uma precisa aparecer no relatório da Fase 2, antes da confirmação.
3. **Evidência antes de afirmação.** Todo finding aponta linhas que você leu. Toda linha marcada com ✓ na validação corresponde a algo que você executou.
4. **Conhecimento por conceito, não por sintaxe.** Os exemplos das referências são em Python e JavaScript, mas os sinais descrevem conceitos. Em outra stack, aplique o equivalente idiomático.
5. **Não encerre processos que você não iniciou.** Se a porta estiver ocupada, use outra.

## Fase 1: Análise

Leia `references/01-project-analysis.md` e siga as heurísticas. Leia **todos** os arquivos de código-fonte do projeto, por inteiro.

Imprima o resumo exatamente neste formato:

```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      <linguagem>
Framework:     <framework + versão>
Dependencies:  <dependências relevantes>
Domain:        <domínio> (<entidades>)
Architecture:  <arquitetura atual em uma frase>
Source files:  <N> files analyzed | ~<L> lines of code
DB tables:     <tabelas>
Endpoints:     <N> routes
================================
```

Siga direto para a Fase 2.

## Fase 2: Auditoria

1. Leia `references/02-anti-patterns-catalog.md` e percorra o catálogo **item por item** contra o código, inclusive a seção de APIs deprecated.
2. Confirme cada linha citada com `grep -n` ou releitura numerada. Descarte o que não conseguir confirmar.
3. Monte o relatório conforme `references/03-report-template.md`, ordenado de CRITICAL a LOW.
4. Salve o relatório no caminho definido acima e imprima o conteúdo **completo** na resposta.
5. Termine com a linha abaixo e **encerre o turno**. Não chame mais nenhuma ferramenta:

```
Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```

Só avance com uma resposta afirmativa dada pelo usuário **depois** do relatório. O pedido inicial, mesmo que diga "refatore tudo", não conta como confirmação. Se a resposta for "não", pare. Se for parcial ("só os CRITICAL"), limite o escopo ao que foi aprovado.

## Fase 3: Refatoração

Leia `references/04-mvc-guidelines.md`, `references/05-refactoring-playbook.md` e `references/06-validation.md`.

1. **Baseline.** Copie o projeto original para um diretório temporário fora dele, suba a cópia e grave a resposta de todos os endpoints, com casos de sucesso e de erro.
2. **Planeje a estrutura.** Adapte ao que existe: em um monólito, crie as camadas; em um projeto já parcialmente organizado, preserve as pastas que funcionam e mova só o que está na camada errada.
3. **Refatore de dentro para fora:** config → banco → models → (services, se necessário) → controllers → views/routes → middlewares → entry point.
4. **Remova o código antigo** que foi substituído. Não deixe duas versões convivendo.
5. **Atualize o que depende da estrutura:** README do projeto, `.env.example`, manifesto de dependências, scripts de seed. O comando original de execução deve continuar funcionando.
6. **Valide** conforme `references/06-validation.md`: boot, comparação com a baseline e nova passada do catálogo. Se algo falhar, corrija e repita a validação inteira.
7. **Limpe:** encerre os servidores que você iniciou e remova do projeto os artefatos de teste (bancos, logs, caches). Não faça commit.

Imprima o resultado:

```
================================
PHASE 3: REFACTORING COMPLETE
================================
## New Project Structure
<árvore de diretórios>

## Validation
  ✓ Application boots without errors
  ✓ Endpoints: <X>/<Y> respostas idênticas à baseline
  ✓ Findings resolvidos: <A>/<B>

## Intentional Contract Changes
<cada diferença em relação à baseline e o motivo, ou "nenhuma">

## Remaining Issues
<findings não resolvidos ou parciais e o motivo, ou "nenhum">
================================
```

Use ✗ no lugar de ✓ quando a verificação falhar ou não tiver sido executada, e explique. Nunca declare "zero anti-patterns" se houver itens pendentes.
