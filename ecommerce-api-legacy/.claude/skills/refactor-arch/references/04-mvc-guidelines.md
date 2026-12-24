# Guidelines de arquitetura MVC (Fase 3)

## Camadas

| Camada | Responsabilidade | Pode | Não pode |
|---|---|---|---|
| **Config** | Ler o ambiente e expor configurações | Ler variáveis de ambiente, falhar cedo | Conter segredos |
| **Models** | Dados e regras da entidade | Queries, mapeamento, invariantes (`is_overdue`) | Conhecer request/response, status HTTP |
| **Controllers** | Fluxo do caso de uso | Validar entrada, chamar models/services, escolher o resultado | Executar SQL, registrar rotas |
| **Views/Routes** | Fronteira HTTP | Mapear método + path para controller, serializar | Conter regra de negócio ou acesso a dados |
| **Services** (opcional) | Regra que envolve várias entidades ou sistemas externos | Orquestrar models em transação, chamar gateway ou email | Conhecer HTTP |
| **Middlewares** | Preocupações transversais | Erros, autenticação, log | Conter regra de um domínio específico |
| **Entry point** | Composition root | Montar app, dependências e rotas | Conter lógica |

Em uma API JSON, a "View" é o roteamento somado à serialização da resposta.

## Direção das dependências

```
entry point → routes → controllers → (services) → models → database → config
```

Nenhuma camada importa outra à sua esquerda. Teste rápido: o model funcionaria em um script de linha de comando, sem o framework web? O controller poderia ser testado com um model falso?

## Estrutura de referência

```
<raiz de código>/
├── config/          settings
├── database/        conexão, schema, seed
├── models/          um arquivo por entidade
├── services/        só se houver regra entre entidades ou integração externa
├── controllers/     um arquivo por domínio
├── views/ ou routes/
├── middlewares/     tratamento de erros, autorização
└── app              composition root
```

Adapte ao contexto:

- **Monólito:** crie a estrutura completa.
- **Projeto parcialmente organizado:** mantenha os nomes de pasta existentes (`routes/` continua `routes/`) e acrescente só as camadas que faltam. Mover arquivos sem ganho aumenta o diff e não melhora nada.
- **Convenção do framework:** se houver uma (Rails, Django, Spring), ela vence esta árvore.
- **Services:** não crie um service que apenas repassa a chamada ao model.
- **Comando de execução:** preserve o original (`python app.py`, `npm start`). Se o entry point mudar de lugar, mantenha um arquivo mínimo no local antigo ou ajuste o script no manifesto.

## Configuração

- Todo valor que muda por ambiente vem de variável de ambiente, lida em **um** módulo.
- Segredo nunca tem valor padrão real. Em desenvolvimento, sem a variável definida, gere um valor aleatório no boot e registre um aviso; em produção, falhe no boot.
- Forneça `.env.example` com os nomes e valores fictícios, e verifique se `.env` está no `.gitignore`.
- Debug desligado por padrão. Host padrão `127.0.0.1`.
- Só documente que o `.env` é carregado se o código realmente o carregar.

## Tratamento de erros

- Exceções de domínio (`NotFoundError`, `ValidationError`) sem conhecimento de HTTP nos models e services; o middleware central as traduz em status.
- Erro inesperado: log completo no servidor, mensagem genérica ao cliente, status 500.
- Mantenha o envelope de erro que o projeto já usa (`{"erro": ...}`, `{"error": ...}` ou texto puro).
- O handler central não pode transformar 404/405 do framework em 500.

## Exceções permitidas ao contrato HTTP

Só estas, e só se listadas em "Contract Changes Requiring Approval" na Fase 2:

1. **Remover campo sensível** da resposta (senha, hash, chave). Os outros campos ficam.
2. **Proteger endpoint perigoso** (AP-05) com token de administração vindo do ambiente. A rota continua existindo: sem token válido, responde 401/403; com token, mantém o comportamento original. Se a variável não estiver configurada, a rota fica bloqueada.
3. **Trocar token falso** por token assinado, no mesmo campo.
4. **Corrigir status** quando a entrada inválida gerava 500 por falta de validação; passa a 400.
5. **Trocar o texto** de mensagem de erro que vazava detalhe interno, ou que deixou de ser verdadeira após a correção.

Exigir autenticação em endpoints comuns que hoje são públicos **quebra os clientes**. Não faça isso por conta própria: registre em "Remaining Issues" como decisão do time.
