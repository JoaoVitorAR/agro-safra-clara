# Talhão Fase 1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Entregar o caderno de campo manual do Talhão com instalação local reproduzível e fluxo completo entre produtor e agrônomo.

**Architecture:** O Next.js consome a API FastAPI com cookie de sessão. Os serviços Python concentram acesso, regras e transações sobre o PostgreSQL. A API encaminha por SSE os eventos confirmados pelo banco para atualizar as telas da fazenda.

**Tech Stack:** Python 3.12, uv, FastAPI, SQLAlchemy 2.0 síncrono, psycopg 3, Alembic, Pydantic v2, PostgreSQL 17, Docker Compose, Next.js 16, TypeScript, Tailwind, TanStack Query e pytest.

**Spec:** [Talhão · Fase 1 · Caderno de campo manual](../specs/2026-12-14-talhao-fase-1-design.md). Ler também [arquitetura](../../arquitetura.md) e `AGENTS.md` na raiz antes de alterar código.

## Global Constraints

- Os serviços ativos e suas dependências são os da Fase 1. ADK, MCP, FAISS, sentence-transformers e clima ficam para fases posteriores.
- O domínio usa nomes em português. Toda mutação de domínio passa por `talhao_core.servicos` e grava uma linha de auditoria junto com a alteração, na mesma transação.
- `servicos.acesso` centraliza a checagem por fazenda em consultas, mutações e eventos. Nas ações sobre um recurso de fazenda, a falta de acesso ao recurso prevalece sobre a checagem de papel.
- O produtor acessa suas fazendas. O agrônomo vê os produtores que cadastrou ou já atende, incluindo os que cadastrou e ainda não têm fazenda.
- O login usa Argon2 e JWT no cookie `talhao_token` com `HttpOnly` e `SameSite=Lax`. A API aceita Bearer para os testes. O frontend usa `proxy.ts` e valida a sessão em `/auth/me`.
- Dose máxima e carência vêm de `regras_bula`. A demonstração usa exclusivamente dados de exemplo. Os produtos de exemplo têm `exemplo = true`.
- Toda regra de negócio nova tem teste em `backend/tests/` com PostgreSQL. Segredos ficam no `.env` local. Cada tarefa concluída roda suas verificações, roda `make test` e recebe um commit pequeno em português com os caminhos da tarefa.

## Review Focus

- Registrar uma aplicação retroativa depois de uma posterior já aprovada mantém a nova pendente se o limite da janela for excedido. Tarefa 5, `test_limite_retroativo`.
- Duas aprovações sobre a mesma pendência debitam uma vez, e dois registros disputando a última vaga só aprovam automaticamente um. Tarefa 5, `test_aprovacao_concorrente` e `test_limite_concorrente`.
- Um produtor cadastrado e ainda sem fazenda aparece para o agrônomo que o cadastrou. Outro agrônomo recebe 404 ao tentar criar uma fazenda para esse produtor. Tarefa 3, `test_produtor_sem_fazenda`.
- Um cliente que perde o acesso ou cuja sessão expira deixa de receber atualizações da fazenda. Tarefa 6, `test_eventos_filtram_acesso_e_expiracao`.
- Uma resposta antiga da prévia e uma reconexão do SSE não deixam o formulário ou as listas em estado desatualizado. Tarefas 7 e 8, roteiro de verificação no navegador.

---

## Mapa de arquivos

| Caminhos | Responsabilidade | Tarefas |
| --- | --- | --- |
| `docker-compose.yml`, `Makefile`, `.env.example`, `.gitignore`, `README.md` | Execução no Windows e no Docker, credenciais locais e roteiro de verificação | 1, 2, 8 |
| `backend/pyproject.toml`, `backend/uv.lock`, `backend/Dockerfile`, `backend/{api,core,agentes,mcp_server,rag}/pyproject.toml` | Ambiente Python, declaração dos pacotes e dependências ativas da fase | 1–6 |
| `backend/core/talhao_core/{config,db,modelos,esquemas,seguranca,auditoria}.py` | Configuração, sessão, modelos e contratos compartilhados | 1–6 |
| `backend/core/talhao_core/servicos/` | Acesso, usuários, fazendas, talhões, produtos, estoque, ocorrências, aplicações, carência e dados de exemplo | 2–6 |
| `backend/alembic.ini`, `backend/migrations/env.py`, `backend/migrations/versions/0001_base.py`, `backend/scripts/seed.py` | Migração inicial e comando de carga | 2 |
| `backend/api/talhao_api/{main,deps,eventos}.py`, `backend/api/talhao_api/rotas/` | Registro de rotas, autenticação, adaptação HTTP e stream SSE | 1, 3–6 |
| `backend/tests/` | Testes HTTP, de migração, de serviço e de concorrência com banco dedicado | 1–6 |
| `frontend/app/`, `frontend/lib/`, `frontend/proxy.ts` | Layouts, sessões, consultas, formulários, painéis e invalidação por eventos | 1, 7, 8 |

## Tarefa 1 · Ambiente local e verificação de saúde

**Arquivos:** Criar `docker-compose.yml`, `Makefile`, `.env.example`, `.gitignore`, `README.md`, `backend/Dockerfile`, `backend/pyproject.toml`, `backend/{core,api,mcp_server,agentes,rag}/pyproject.toml`, os `__init__.py` dos cinco pacotes, `backend/core/talhao_core/{config,db}.py`, `backend/api/talhao_api/main.py`, `backend/tests/test_saude.py`, `frontend/Dockerfile` e o app inicial de `frontend/`. Versionar `backend/uv.lock` e `frontend/package-lock.json`.

**Interfaces:** `talhao_api.main:app`, `talhao_core.db.SessionLocal` e `sessao() -> Iterator[Session]`. `GET /health` responde `200 {"status":"ok"}` ao consultar o banco e `503` se a consulta falhar. O grupo dev instala pytest e o cliente de teste da API.

- [ ] Criar os arquivos mínimos de build e subir os serviços `db`, `api` e `frontend` nas portas 5432, 8000 e 3000. Manter o ambiente uv fora do diretório montado pelo volume da API e `node_modules` no contêiner do frontend. Usar a rede do Compose para `DATABASE_URL` e `http://localhost:8000` para as chamadas do navegador.
- [ ] Escrever `test_health_com_banco` e `test_health_sem_banco`. Verificar `assert resposta.json() == {"status": "ok"}` com a consulta real e `assert resposta.status_code == 503` quando a consulta falha por erro simulado da dependência.
- [ ] Rodar `docker compose exec -T api uv run --package talhao-api pytest tests/test_saude.py -q` e confirmar a falha até expor o endpoint.
- [ ] Implementar `sessao()` com fechamento da sessão, `/health` com consulta leve de conexão e CORS com a origem configurada e credenciais habilitadas. Implementar `make up` e `make test` com Docker Compose e o script `typecheck` com `tsc --noEmit` no manifesto do frontend. Documentar a preparação de `.env` no PowerShell com `Copy-Item .env.example .env` em instalação nova e preenchimento do segredo local.
- [ ] Rodar `docker compose config --quiet`, `make up`, `Invoke-RestMethod http://localhost:8000/health`, `Invoke-WebRequest http://localhost:3000` e `make test`. Esperar configuração válida, API saudável, frontend HTTP 200 e os dois testes verdes.
- [ ] Commit `chore: prepara ambiente local do Talhão`.

## Tarefa 2 · Migração, auditoria e dados fictícios

**Arquivos:** Criar `backend/alembic.ini`, `backend/migrations/{env.py,script.py.mako,versions/0001_base.py}`, `backend/core/talhao_core/{modelos,esquemas,seguranca,auditoria}.py`, `backend/core/talhao_core/servicos/exemplos.py`, `backend/scripts/{__init__,seed}.py`, `backend/tests/{conftest,test_migracao,test_seed}.py`. Atualizar `Makefile`, `.env.example` e `README.md`.

**Interfaces:** `Base` e os modelos em `talhao_core.modelos`. `Contexto(usuario_id: UUID | None, origem: Literal["manual", "agente"], ferramenta: str | None = None)` e `auditar(db, ctx, acao, entidade, entidade_id, antes, depois) -> None` em `auditoria.py`. `gerar_hash(senha: str) -> str` em `seguranca.py`. `criar_exemplos(db: Session, ctx: Contexto) -> None` em `servicos.exemplos`, chamado por `python -m scripts.seed`.

- [ ] Escrever `test_migracao_cria_schema_e_gatilhos` com assertivas sobre as nove tabelas, os três enums e os gatilhos de `aplicacoes` e `ocorrencias`. Usar banco de teste dedicado, cujo nome termina em `_test`, para migração e limpeza das fixtures. Escrever `test_seed_reexecutavel` com as mesmas contagens após duas execuções. Esperar `assert contagens == (1, 2, 2, 6, 10)` na ordem agrônomos, produtores, fazendas, talhões e produtos, e `assert all(produto.exemplo for produto in produtos)`.
- [ ] Rodar `docker compose exec -T api uv run --package talhao-api pytest tests/test_migracao.py tests/test_seed.py -q`. Confirmar falha por migração ou carga ainda ausentes.
- [ ] Criar os modelos e a migração conforme a arquitetura, incluindo `usuarios.cadastrado_por`, `aplicacoes.motivo_recusa` e os gatilhos de evento. Configurar Alembic para obter a URL de `config.py`, e criar o banco de teste no setup local. No seed, inserir via serviço, usar chaves estáveis para repetir sem recriar ou sobrescrever dados e registrar auditoria com ator de bootstrap nulo permitido. O seed oferece regras fictícias revisadas e não revisadas e saldo para os fluxos de demonstração. Guardar hashes e omitir senhas e hashes dos registros de auditoria.
- [ ] Adicionar `make migrate` e `make seed` com o Alembic e o módulo `scripts.seed` dentro do contêiner da API.
- [ ] Rodar `make migrate`, `make seed` duas vezes e `make test`. Esperar migração em `head`, contagens estáveis e testes verdes.
- [ ] Commit `feat: cria schema e dados fictícios do Talhão`.

## Tarefa 3 · Sessão, produtores e fazendas

**Arquivos:** Criar `backend/api/talhao_api/deps.py`, `backend/api/talhao_api/rotas/{auth,usuarios,fazendas}.py`, `backend/core/talhao_core/servicos/{acesso,usuarios,fazendas}.py`, `backend/tests/{test_auth,test_acesso}.py`. Atualizar `main.py`, `seguranca.py`, `esquemas.py` e as fixtures.

**Interfaces:** `criar_token(usuario_id: str, papel: str) -> str`, `ler_token(token: str) -> dict`, `usuario_atual(...) -> Usuario` e `contexto_manual(usuario: Usuario) -> Contexto`. `fazenda_visivel(db: Session, ctx: Contexto, fazenda_id: UUID) -> Fazenda`, `talhao_visivel(db: Session, ctx: Contexto, talhao_id: UUID) -> Talhao` e `ids_fazendas_visiveis(db: Session, ctx: Contexto) -> set[UUID]`. `UsuarioSaida` expõe `id`, `nome`, `email`, `papel` e `ativo`.

- [ ] Escrever `test_login_cookie_e_perfil`, `test_logout_e_token_expirado`, `test_fazenda_alheia_retorna_404` e `test_produtor_sem_fazenda`. Verificar `HttpOnly` e `SameSite=lax` no `Set-Cookie`, 401 para senha inválida, cookie removido ou token vencido, ausência de `senha_hash` na resposta, `assert produtor_id in ids_do_criador` e `assert outro_agronomo_criando_fazenda.status_code == 404`.
- [ ] Rodar `docker compose exec -T api uv run --package talhao-api pytest tests/test_auth.py tests/test_acesso.py -q`. Confirmar falha pela falta de autenticação e rotas.
- [ ] Implementar `/auth/login`, `/auth/logout`, `/auth/me`, GET e POST de `/usuarios` e `/fazendas`. Usar `COOKIE_SECURE` e `JWT_EXPIRA_HORAS`. Carregar papel e estado ativo do usuário no banco. Vincular novos produtores ao agrônomo autenticado e permitir a criação de fazenda para produtor visível, sempre com o agrônomo da sessão como responsável. Centralizar em `acesso.py` os filtros por dono e responsável. Mapear as exceções de domínio para 401, 403, 404, 409 e 422 conforme a arquitetura.
- [ ] Rodar `make test`. Esperar login, logout, expiração, filtros e auditoria verdes.
- [ ] Commit `feat: implementa sessão e acesso por fazenda`.

## Tarefa 4 · Talhões, produtos, estoque e ocorrências

**Arquivos:** Criar `backend/core/talhao_core/servicos/{talhoes,produtos,estoque,ocorrencias}.py`, `backend/api/talhao_api/rotas/{talhoes,produtos,estoque,ocorrencias}.py`, `backend/tests/test_operacoes_fazenda.py`. Atualizar `esquemas.py` e `main.py`.

**Interfaces:** `talhoes.criar(db: Session, ctx: Contexto, fazenda_id: UUID, dados: TalhaoEntrada) -> Talhao`, `estoque.registrar_entrada(db: Session, ctx: Contexto, fazenda_id: UUID, dados: EntradaEstoque) -> Estoque`, `ocorrencias.registrar(db: Session, ctx: Contexto, fazenda_id: UUID, dados: OcorrenciaEntrada) -> Ocorrencia`. Expor as rotas de talhões, produtos, estoque e ocorrências da arquitetura, com HTTP 201 nas criações.

- [ ] Escrever `test_criar_talhao_e_ocorrencia`, `test_entrada_de_estoque`, `test_busca_por_ingrediente` e testes de 404 para IDs de outra fazenda. A entrada de `Decimal("0.250")` em saldo de `Decimal("1.000")` produz `Decimal("1.250")`, com uma nova auditoria. Área zero, entrada não positiva e talhão informado fora da fazenda da rota retornam 422, 422 e 404, respectivamente.
- [ ] Rodar `docker compose exec -T api uv run --package talhao-api pytest tests/test_operacoes_fazenda.py -q`. Confirmar falhas enquanto as rotas estiverem ausentes.
- [ ] Implementar os serviços e registrá-los pela API. Reusar `servicos.acesso`, validar unidades e usar `Decimal` para quantidades. A entrada adquire bloqueio da linha de `fazendas` antes de consultar ou atualizar o saldo. Cada mutação confirma dados e auditoria juntos antes de responder.
- [ ] Rodar `make test`. Esperar saldo, isolamento, busca e auditoria verdes.
- [ ] Commit `feat: cadastra talhões e movimenta o estoque`.

## Tarefa 5 · Prévia, registro e decisão de aplicações

**Arquivos:** Criar `backend/core/talhao_core/servicos/aplicacoes.py`, `backend/api/talhao_api/rotas/aplicacoes.py`, `backend/tests/{test_aplicacoes,test_aplicacoes_concorrencia}.py`. Atualizar `backend/core/talhao_core/esquemas.py` e `backend/api/talhao_api/main.py`.

**Interfaces:** `validar(db: Session, ctx: Contexto, dados: AplicacaoEntrada) -> Validacao`, `registrar(db: Session, ctx: Contexto, dados: AplicacaoEntrada) -> Aplicacao`, `aprovar(db: Session, ctx: Contexto, aplicacao_id: UUID) -> Aplicacao`, `recusar(db: Session, ctx: Contexto, aplicacao_id: UUID, motivo: str) -> Aplicacao`. `Validacao` expõe `aprovada: bool` e `motivos_pendencia: list[str]`. `AplicacaoSaida` inclui IDs, dados registrados, `status`, `origem`, `motivos_pendencia`, `motivo_recusa`, `revisado_por` e `revisado_em`.

- [ ] Escrever testes parametrizados para os seis critérios de pendência e os erros de entrada. Em `test_previa_e_registro`, verificar `assert previa.motivos_pendencia == registro.motivos_pendencia`, `assert total_aplicacoes_apos_previa == total_aplicacoes_antes` e que a prévia deixa estoque e auditoria intactos. Em `test_aprovacao_automatica`, uma dose fictícia de `Decimal("0.500")` em `Decimal("2.00")` ha consome `Decimal("1.000")` da unidade cadastrada.
- [ ] Escrever `test_limite_retroativo` com limite fictício de 1, aplicação aprovada na data D, e registro na data D menos 364 dias, que fica pendente. Na data D menos 365 dias, o primeiro registro fica fora da janela. Em `test_aprovacao_sem_saldo`, verificar 409 e ausência de alteração e auditoria. Em `test_aprovacao_concorrente`, usar duas sessões reais e esperar códigos `[200, 409]` e um débito. Em `test_limite_concorrente`, usar duas criações simultâneas sobre a última vaga e esperar status `["aprovada", "pendente"]`. Usar sincronização com limite de tempo, sem depender de `sleep` para provocar disputa.
- [ ] Rodar `docker compose exec -T api uv run --package talhao-api pytest tests/test_aplicacoes.py tests/test_aplicacoes_concorrencia.py -q`. Confirmar falha porque as operações ainda não existem.
- [ ] Implementar as rotas previstas na arquitetura. A prévia acessa apenas leituras. Registro, decisão e entrada manual compartilham a ordem de bloqueio da fazenda, com nova leitura de saldo e estado dentro da transação. Para data D, consultar aplicações aprovadas do produto no talhão entre D−364 e D+364. Contar a nova aplicação em cada janela inclusiva que termina em D ou em uma data aprovada posterior desse intervalo. Marcar pendência se algum total exceder a regra. Na decisão, aprovar revalida saldo e recusar persiste o motivo, ambos com trilha na auditoria.
- [ ] Rodar `make test`. Esperar os seis motivos, limites retroativos, concorrência e revisões verdes.
- [ ] Commit `feat: valida aplicações e revisa pendências`.

## Tarefa 6 · Carência, resumo e eventos

**Arquivos:** Criar `backend/core/talhao_core/servicos/{carencia,dashboard}.py`, `backend/api/talhao_api/{eventos.py,rotas/dashboard.py}`, `backend/tests/{test_carencia,test_dashboard,test_eventos}.py`. Atualizar `esquemas.py` e `main.py`.

**Interfaces:** `carencia.resumo(db: Session, ctx: Contexto, fazenda_id: UUID, hoje: date) -> list[CarenciaTalhao]`, em que `CarenciaTalhao` contém `talhao_id`, `nome`, `situacao` e `data_fim: date | None`. `situacao` usa `sem_aplicacoes`, `indeterminada`, `em_carencia` ou `encerrada`. `dashboard.resumo(db: Session, ctx: Contexto) -> ResumoDashboard`, com `pendencias_por_fazenda`, `estoque_baixo` e `aplicacoes_por_origem`. `GET /eventos` emite `tabela`, `acao`, `id` e `fazenda_id` no payload SSE.

- [ ] Escrever `test_carencia_maior_data`, `test_carencia_indeterminada_mesmo_apos_aprovacao`, `test_recusa_recalcula_carencia` e `test_estoque_baixo`. A aplicação fictícia em 1 de dezembro com 15 dias de carência resulta em `date(2026, 12, 16)`. Se houver registro relevante sem regra revisada, verificar `assert situacao == "indeterminada"` e `assert data_fim is None`. No resumo, `Decimal("0.999")` aparece como baixo e `Decimal("1.000")` fica fora do alerta.
- [ ] Escrever `test_eventos_notificam_apos_commit` com conexão real no PostgreSQL e `test_eventos_filtram_acesso_e_expiracao` para evento da própria fazenda, fazenda alheia, sessão expirada e acesso que deixou de existir. Confirmar que rollback não produz evento e que cada teste tem tempo limite de espera.
- [ ] Rodar `docker compose exec -T api uv run --package talhao-api pytest tests/test_carencia.py tests/test_dashboard.py tests/test_eventos.py -q`. Confirmar falhas enquanto respostas e stream estiverem ausentes.
- [ ] Implementar `/dashboard/carencia`, `/dashboard/resumo` e `/eventos`. Calcular carência pela maior data determinada com a precedência do estado indeterminado. Ordenar fazendas e talhões de forma estável. Usar uma conexão de escuta do PostgreSQL por processo e `EventSourceResponse` com ping a cada 15 segundos. Revalidar sessão e acesso ao encaminhar o evento, liberando as conexões de consulta entre eventos e removendo inscrições no encerramento do stream.
- [ ] Rodar `make test`. Esperar painéis filtrados e eventos confirmados exclusivamente para as sessões autorizadas.
- [ ] Commit `feat: calcula carência e publica eventos da fazenda`.

## Tarefa 7 · Área do produtor

**Arquivos:** Criar `frontend/proxy.ts`, `frontend/lib/{api,contratos,consultas,eventos}.ts`, `frontend/app/providers.tsx`, `frontend/app/login/page.tsx`, `frontend/app/produtor/{layout,page}.tsx`, `frontend/app/produtor/{aplicacoes,estoque,ocorrencias}/page.tsx`. Atualizar `frontend/app/{layout,page}.tsx`, `frontend/app/globals.css` e o manifesto somente para dependências previstas.

**Interfaces:** `api<T>(caminho: string, opcoes?: RequestInit): Promise<T>` usa `credentials: "include"`. `usarEventos(queryClient: QueryClient): void` abre a conexão com credenciais e invalida as consultas da fazenda informada. Chaves compartilhadas `['aplicacoes', fazendaId]`, `['estoque', fazendaId]`, `['ocorrencias', fazendaId]`, `['carencia', fazendaId]` e `['resumo']`.

- [ ] Registrar no README o roteiro inicial do produtor. Visitar `/produtor` sem sessão deve levar ao login. Após login, selecionar fazenda, criar talhão, somar entrada, registrar ocorrência e criar uma aplicação manual. Escrever os resultados esperados antes da implementação e verificar a ausência das telas no app inicial.
- [ ] Implementar provedor de queries, login e logout, redirecionamentos e layout autenticado. Usar cookie no proxy como verificação inicial. No layout, aguardar `/auth/me` chamado pelo navegador com credenciais antes de abrir a área privada. Exibir mensagem de autenticação inválida no formulário e redirecionar sessão vencida nas telas privadas. Manter as telas legíveis também em viewport estreita.
- [ ] Montar consultas e formulários de talhão, estoque, ocorrência e aplicação. Usar data no formato `YYYY-MM-DD`, unidade do produto e contratos retornados pela API. Disparar a prévia com dados válidos e associar a resposta ao conjunto de campos enviado. Ignorar a resposta de dados que o usuário já alterou. Mostrar motivos, status, origem e feedback de erro ou sucesso. Depois de uma entrada manual, invalidar estoque e resumo.
- [ ] Abrir SSE com a sessão autenticada no layout. Invalidar em `open` para recuperar dados atuais após perda de conexão e direcionar cada evento recebido às chaves da fazenda. Fechar o stream ao deixar a área autenticada.
- [ ] Rodar `docker compose exec -T frontend npm run typecheck`, `make test` e o roteiro no navegador. Com rede lenta, editar a dose duas vezes e confirmar que a prévia final corresponde à última entrada.
- [ ] Commit `feat: entrega o caderno de campo do produtor`.

## Tarefa 8 · Área do agrônomo e verificação de ponta a ponta

**Arquivos:** Criar `frontend/app/agronomo/{layout,page}.tsx`, `frontend/app/agronomo/{aprovacoes,produtores}/page.tsx` e `frontend/app/agronomo/fazendas/[id]/page.tsx`. Atualizar `frontend/lib/{api,contratos,consultas}.ts` e `README.md`.

**Interfaces:** Reusar os contratos HTTP, as chaves de consultas e o hook SSE da Tarefa 7. A fila consome `GET /fazendas/{id}/aplicacoes?status=pendente` para as fazendas visíveis. `POST /aplicacoes/{id}/aprovar` e `POST /aplicacoes/{id}/recusar` retornam a aplicação atualizada. A recusa envia `{ "motivo": "…" }`.

- [ ] Registrar no README o roteiro de aceitação completo com dois contextos de navegador isolados, permitindo sessões de produtor e agrônomo ao mesmo tempo. Incluir um terceiro contexto para o outro produtor. Cada fluxo lista URL, ação e resultado esperado.
- [ ] Implementar o layout, o painel, a fila, o cadastro de produtor e fazenda e a visão detalhada. Permitir recusa após informar motivo. Se a aprovação retornar 409 por estoque insuficiente, exibir o erro e manter a pendência visível. Mostrar no histórico os motivos originais e, quando houver, o motivo de recusa.
- [ ] Em uma instalação limpa com volume novo, rodar `make up`, `make migrate`, `make seed`, `make test` e `docker compose exec -T frontend npm run typecheck`. Usar projeto ou volume de verificação independente e preservar o banco em uso. Confirmar que o seed oferece os casos de aprovação, pendência e carência documentados.
- [ ] Executar o roteiro no navegador com as sessões separadas. Criar uma pendência na sessão do produtor e aguardar a fila atualizar sem recarregar. Aprovar e verificar status, saldo e painel nas abas apropriadas. Recusar outro registro e conferir o motivo e a carência. Derrubar e restaurar a conexão de uma aba para verificar recuperação dos dados. Confirmar que o produtor de outra fazenda mantém seus próprios dados e que a API responde 404 ao recurso alheio.
- [ ] Conferir este roteiro com a tabela de aceitação da spec e registrar no README os comandos e as ações confirmados.
- [ ] Commit `feat: entrega revisão agronômica e fluxo completo`.
