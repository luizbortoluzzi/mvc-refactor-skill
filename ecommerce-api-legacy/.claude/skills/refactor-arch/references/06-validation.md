# Validação (Fase 3)

O objetivo é provar que o comportamento se manteve. "Subiu sem erro" não basta.

## 1. Ambiente

- Trabalhe em um diretório temporário **fora do projeto**: ambiente virtual, dependências, cópia do original, bancos e resultados.
- Python: `python3 -m venv <tmp>/venv`. Node: `npm ci` na cópia; no projeto, `node_modules` só se estiver no `.gitignore`.
- Escolha portas livres. Se a porta estiver fixa no código original, altere **a cópia**, nunca o original.
- Use dados fictícios. Não envie email nem chame gateways reais.

## 2. Baseline (antes de editar)

1. Suba a cópia do original com banco limpo e, se houver, o seed.
2. Escreva um script que percorra o inventário de endpoints da Fase 1 e grave método, path, status e corpo. Para cada endpoint, cubra:
   - o caso de sucesso;
   - cada ramo de erro visível no código (campo ausente, valor inválido, id inexistente, conflito);
   - uma leitura após cada escrita, para provar que o dado foi gravado.
3. Normalize o que varia entre execuções: timestamps, tokens, ordem quando não é garantida.

## 3. Comparação (depois de editar)

1. Suba o projeto refatorado com banco limpo e rode o **mesmo** script, na mesma ordem.
2. Compare respostas uma a uma: status, campos e valores.
3. Toda diferença precisa corresponder a uma linha de "Contract Changes Requiring Approval". Se não corresponder, é regressão: corrija.

## 4. Verificações adicionais

- [ ] O comando original de execução funciona a partir da raiz do projeto.
- [ ] O boot funciona sem nenhuma variável de ambiente (modo desenvolvimento).
- [ ] Endpoints protegidos: bloqueados sem token, com token errado e sem a variável configurada; funcionam com o token certo.
- [ ] Banco **já existente**, criado pela versão antiga, continua funcionando. Se o formato da senha mudou, o login de um usuário antigo funciona.
- [ ] Falha no meio de uma escrita em etapas não deixa dados parciais.
- [ ] Uma entrada com aspas (`D'Agua`, `' OR 1=1 --`) é tratada como dado.
- [ ] O número de queries das listagens não cresce com o número de registros.
- [ ] Nenhum aviso de deprecation no log.

## 5. Nova passada do catálogo

Percorra os findings da Fase 2 e marque cada um: **resolvido**, **parcial** ou **pendente**, com evidência no código novo. Procure também problemas que a refatoração possa ter introduzido: código duplicado entre camadas, imports sem uso, services vazios, ciclo de imports.

## 6. Limpeza

Encerre pelo PID apenas os servidores que você iniciou. Confira com `git status --short` que restaram somente mudanças intencionais.
