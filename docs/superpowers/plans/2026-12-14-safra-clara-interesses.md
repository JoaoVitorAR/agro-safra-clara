# Safra Clara Formulário de Interesse Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Receber contatos na landing page e dar ao agrônomo responsável uma fila para acompanhar o retorno.

**Architecture:** O formulário chama a API pública, que atribui o pedido a um agrônomo ativo configurado e grava o dado com auditoria. O painel usa as consultas autenticadas do mesmo backend e o agrônomo inicia o contato manualmente pelo WhatsApp.

**Tech Stack:** Next.js 16, TypeScript, TanStack Query, FastAPI, Pydantic v2, SQLAlchemy 2.0, PostgreSQL, Alembic, pytest, Playwright e Docker Compose.

**Spec:** [Safra Clara · Formulário de interesse](../specs/2026-12-14-safra-clara-interesses-design.md). Ler `AGENTS.md` e as seções de [API e banco](../../arquitetura.md).

## Global Constraints

- A instalação define `AGRONOMO_INTERESSES_EMAIL` na API. Cada interesse guarda o ID do responsável na criação.
- O pedido é visível somente ao agrônomo atribuído. O formulário é público e mantém o fluxo atual de **Entrar**.
- As escritas passam pela camada de serviço e são auditadas na mesma transação. A auditoria guarda apenas identificador, estado e responsável.
- A landing page renderiza o conteúdo público mesmo com a API indisponível. O formulário funciona por teclado, a 360 px e em desktop.
- Usar a stack existente e mensagens de commit padrão em português. Aplicar a migração no volume Docker existente e verificar os fluxos atuais.

## Review Focus

- Dois envios simultâneos com o mesmo telefone formatado de formas diferentes criam um pedido novo. Tarefa 1, `test_envio_concorrente_idempotente`.
- E-mail configurado para conta inválida ou inativa devolve `503` e preserva o banco. Tarefa 1, `test_responsavel_indisponivel`.
- Agrônomo diferente do atribuído recebe `404` ao marcar contato. Tarefa 2, `test_isolamento_da_fila`.
- Clique repetido para marcar contato preserva a data e grava uma única transição. Tarefa 2, `test_marcar_contato_idempotente`.
- Uma falha temporária da API mantém os campos no formulário e permite tentar novamente. Tarefa 3, `lp_envia_e_recupera_de_falha`.

---

## Mapa de arquivos

| Caminho | Responsabilidade |
| --- | --- |
| `backend/migrations/versions/0003_interesses.py`, `backend/core/talhao_core/modelos.py` | Tabela, vínculo com o agrônomo, estados e índice de deduplicação |
| `.env.example`, `backend/core/talhao_core/config.py` | E-mail da conta responsável pela entrada de novos pedidos |
| `backend/core/talhao_core/esquemas.py`, `backend/core/talhao_core/servicos/interesses.py` | Validação, normalização, atribuição, isolamento e auditoria |
| `backend/api/talhao_api/rotas/interesses.py`, `backend/api/talhao_api/main.py` | Rotas públicas e privadas e contratos de resposta |
| `backend/tests/conftest.py`, `backend/tests/test_fluxos.py`, `backend/tests/test_interesses.py` | Fixture PostgreSQL compartilhada e integração HTTP, isolamento, erros e concorrência |
| `frontend/app/agronomo/interesses/page.tsx`, `frontend/app/agronomo/painel.tsx`, `frontend/app/area.tsx`, `frontend/lib/contratos.ts` | Lista do responsável, contagem e controle de atendimento |
| `frontend/app/interesse-form.tsx`, `frontend/app/page.tsx`, `frontend/app/landing.css` | Formulário público e navegação na landing page |
| `README.md`, `docs/arquitetura.md` | Configuração, rotas, tabela e roteiro de teste |

## Tarefa 1 · Receber e gravar interesse

**Arquivos:** Criar `backend/migrations/versions/0003_interesses.py`, `backend/core/talhao_core/servicos/interesses.py`, `backend/api/talhao_api/rotas/interesses.py`, `backend/tests/conftest.py` e `backend/tests/test_interesses.py`. Alterar `modelos.py`, `esquemas.py`, `config.py`, `main.py`, `test_fluxos.py` e `.env.example` nos caminhos acima.

**Interfaces:** `InteresseEntrada(nome: str, whatsapp: str)` valida os dois campos. `normalizar_whatsapp(valor: str) -> str` devolve dígitos com o prefixo `55`. `registrar(db: Session, ctx: Contexto, dados: InteresseEntrada) -> None` registra ou reconhece um reenvio. `POST /interesses` retorna `202` e `{"mensagem": "Recebemos seu interesse."}`.

- [ ] Mover a fixture PostgreSQL `sistema` de `test_fluxos.py` para `conftest.py` para usar o mesmo banco dedicado e o mesmo isolamento por schema nos dois arquivos de teste.
- [ ] Escrever `test_envio_publico`, `test_envio_concorrente_idempotente` e `test_responsavel_indisponivel`. Usar sessões independentes e duas formatações do mesmo número de teste. Verificar `assert status_codes == [202, 202]`, `assert total_novos == 1` e `assert criacoes_auditadas == 1`. Cobrir nome vazio, número fora do formato e configuração ausente ou inativa.
- [ ] Rodar `docker compose build api` e `docker compose run --rm --no-deps api uv run --locked pytest -q tests/test_interesses.py`. A execução usa a imagem com os testes novos e deve detectar a ausência da rota ou das interfaces.
- [ ] Criar a migração após `0002_multiculturas` com FK `agronomo_id → usuarios.id`, verificações de estado e índice único parcial `(agronomo_id, whatsapp) WHERE status = 'novo'`.
- [ ] Implementar os esquemas e o serviço. Após validar a formatação, acrescentar `55` aos números nacionais de 10 ou 11 dígitos. Aceitar números de 12 ou 13 dígitos apenas quando começam por `55`. Localizar por e-mail o agrônomo ativo e usar `INSERT ... ON CONFLICT DO NOTHING ... RETURNING id` ligado ao índice parcial. Auditar somente quando há uma criação. O visitante recebe a mesma resposta nos dois casos.
- [ ] Expor `POST /interesses` com `Contexto(None, "manual")`. Mapear `422` para validação e `503` para responsável indisponível. A resposta pública contém apenas a mensagem de recebimento.
- [ ] Rodar `make up`, `make migrate`, o teste focado e `make test`. Verificar que o volume existente segue ativo. Commit `feat: recebe pedidos de interesse na Safra Clara`.

## Tarefa 2 · Fila e acompanhamento do agrônomo

**Arquivos:** Ampliar `interesses.py` no serviço e na API, `backend/tests/test_interesses.py`, `frontend/app/area.tsx`, `frontend/app/agronomo/painel.tsx` e `frontend/lib/contratos.ts`. Criar `frontend/app/agronomo/interesses/page.tsx`.

**Interfaces:** `listar(db: Session, ctx: Contexto) -> list[Interesse]` e `marcar_contatado(db: Session, ctx: Contexto, interesse_id: UUID) -> Interesse` usam papel e titularidade. `InteresseSaida` expõe `id`, `nome`, `whatsapp`, `status`, `criado_em`, `contatado_em`. `GET /interesses` retorna a lista ordenada. `POST /interesses/{id}/contatar` retorna o item atualizado.

- [ ] Escrever `test_isolamento_da_fila` com dois agrônomos e um produtor. Verificar `assert produtor.get("/interesses").status_code == 403`, fila vazia para o agrônomo alheio e `404` ao tentar marcar o pedido de outra pessoa.
- [ ] Escrever `test_marcar_contato_idempotente` para verificar a mesma data em duas tentativas e uma única auditoria de contato. Escrever `test_novo_interesse_depois_de_contatado` para o próximo envio do mesmo número e `test_troca_de_responsavel_preserva_atribuicao` para confirmar que pedidos anteriores continuam com o responsável original.
- [ ] Rodar `docker compose build api` e `docker compose run --rm --no-deps api uv run --locked pytest -q tests/test_interesses.py`. Confirmar as falhas esperadas antes de adicionar as rotas privadas.
- [ ] Implementar as rotas privadas usando o contexto autenticado existente. Listar apenas os registros atribuídos ao agrônomo, novos primeiro e por data decrescente. Na atualização, buscar o pedido com filtro por `agronomo_id` e bloqueio de linha, alterar para `contatado` uma vez e gravar `contatado_em` e auditoria na mesma transação.
- [ ] Montar `/agronomo/interesses` com nome, telefone, data e estado. O link **Abrir WhatsApp** usa `https://wa.me/{whatsapp}` com o número normalizado. **Marcar como contatado** altera o estado e invalida a consulta `['interesses']`. Adicionar o item de menu e o atalho com contagem de novos em `/agronomo` usando a mesma consulta.
- [ ] Rodar `make up`, `make test` e `docker compose exec -T frontend npm run typecheck`. No navegador, conferir o `href` do WhatsApp, confirmar que abrir a conversa preserva o estado e testar separadamente o botão de marcar contato. Usar dados fictícios e verificar o destino sem enviar mensagem a um número real. Commit `feat: organiza a fila de interessados do agrônomo`.

## Tarefa 3 · Formulário na landing page e verificação integrada

**Arquivos:** Criar `frontend/app/interesse-form.tsx`. Alterar `frontend/app/page.tsx`, `frontend/app/landing.css`, `README.md` e `docs/arquitetura.md`.

**Interfaces:** `InteresseForm()` recebe nome e WhatsApp, chama `POST /interesses` e concentra os estados de envio, sucesso e falha. A LP tem o link **Tenho interesse** para `#interesse`. A confirmação usa o texto da spec após a resposta `202`.

- [ ] Registrar o cenário `lp_envia_e_recupera_de_falha` no roteiro de navegador. Verificar `href="#interesse"`, foco visível, valores preservados após `503`, confirmação após reenviar e página visível com a API bloqueada. Rodar na base atual e confirmar a ausência do formulário.
- [ ] Criar o formulário com rótulos, `type="tel"`, `autoComplete="tel"`, limites coerentes com o backend, aviso sobre o contato e mensagens anunciadas. Desabilitar envios concorrentes na interface. Fazer somente o formulário depender da API e manter **Entrar** com destino `/login`.
- [ ] Documentar o e-mail do responsável, os comandos e o percurso LP → fila → contato. Atualizar tabela, rotas e regras de acesso na arquitetura.
- [ ] Rodar `make up`, `make test` e `docker compose exec -T frontend npm run typecheck`. No navegador, enviar um pedido a partir de uma sessão anônima em 360 px, abrir a fila em outra sessão e marcar o contato. Conferir o contador, o estado na lista, o caso com API bloqueada e o login já existente. Commit `feat: recebe interesse de produtores na página inicial`.
