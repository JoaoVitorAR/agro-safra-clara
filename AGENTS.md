# Talhão

Caderno de campo para agricultura. O produtor planeja aplicações por talhão, o agrônomo revisa o plano e o produtor confirma a execução. O chat está previsto para a fase 2.

A especificação completa está em `docs/arquitetura.md`. Antes de começar uma tarefa, leia a seção correspondente e os critérios de pronto da fase atual.

## Fase atual

Fase 1: base sem IA. Não instale ADK, MCP, FAISS nem sentence-transformers antes da fase 2.

## Stack

- **Backend:** Python 3.12, workspace do uv em `backend/` (pacotes `talhao-core`, `talhao-api`, `talhao-mcp`, `talhao-agentes`, `talhao-rag`), FastAPI, SQLAlchemy 2.0 síncrono com psycopg 3, Alembic, Pydantic v2, pydantic-settings.
- **Login:** `pwdlib[argon2]` para senha e `PyJWT` para o token, que vai no cookie httpOnly `talhao_token`. A dependência também aceita `Authorization: Bearer` para testes.
- **Tempo real:** `LISTEN/NOTIFY` do Postgres no canal `talhao_eventos`, repassado por SSE com `sse-starlette`.
- **Banco:** PostgreSQL 17.
- **Front:** Next.js 16 com App Router, TypeScript, Tailwind e TanStack Query. Use `proxy.ts`, não `middleware.ts`.
- **Fase 2:** Google ADK, FastMCP do SDK oficial de MCP (Streamable HTTP), `faiss-cpu`, `rank-bm25`, `sentence-transformers`, PyMuPDF. Modelo: Gemini pela API do AI Studio.
- **Fase 3:** LangGraph e `a2a-sdk` para o agente de clima, que o orquestrador chama com `RemoteA2aAgent`.

## Comandos

- `make up`: sobe db, api e frontend
- `make migrate`: aplica as migrações do Alembic
- `make seed`: cria os dados de exemplo
- `make test`: roda o pytest dentro da api
- `make agentes`: sobe também o servidor MCP (fase 2)
- `make ingest`: processa os PDFs de `dados/bulas` (fase 2)

## Regras do projeto

1. Toda escrita no banco passa por `talhao_core.servicos`. Rotas e tools MCP não fazem SQL direto.
2. Toda função de serviço recebe um `Contexto` (usuario_id, origem, ferramenta) e grava uma linha em `auditoria` na mesma transação.
3. O acesso por fazenda é checado em `servicos.acesso`. Sem acesso, a resposta é 404, nunca 403.
4. `usuario_id` e `fazenda_id` nunca vêm do modelo de linguagem. Nas tools MCP eles são sobrescritos pelo callback `injetar_identidade` a partir do estado da sessão.
5. Dose máxima e carência vêm só de `regras_bula`. O LLM não decide se uma dose é permitida, e nenhum agente sugere dose.
6. Nomes de domínio em português (tabelas, colunas, serviços, rotas). Termos de framework ficam como o framework escreve.
7. Toda regra de negócio nova vem com teste em `backend/tests/`. Rode `make test` antes de dar uma tarefa por concluída.
8. Os produtos de demonstração do seed são fictícios e ficam marcados com `exemplo = true`. O catálogo de referência usa dados de bulas identificados por fonte e página.
9. Não adicione dependência fora da stack acima sem explicar o motivo na mensagem de commit.
10. Segredos ficam só no `.env`, que não vai para o git. Mantenha o `.env.example` atualizado.

## Ao terminar uma tarefa

- Rode os testes.
- Se mudou rota, tabela ou decisão, atualize `docs/arquitetura.md`.
- Faça um commit pequeno, com mensagem em português.
