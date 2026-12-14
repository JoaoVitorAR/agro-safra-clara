# Safra Clara Frontend Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Entregar a identidade Safra Clara, uma landing page pública que explica o produto e uma experiência autenticada que prioriza as rotinas de produtores de café e agrônomos.

**Architecture:** A atualização usa o App Router existente. A landing page renderiza a partir de conteúdo e imagens locais, enquanto login e painéis mantêm os contratos atuais de sessão, API e SSE. Os atalhos levam a fazenda selecionada no parâmetro `fazenda`, validado contra a lista já autorizada para o usuário.

**Tech Stack:** Next.js 16, TypeScript, Tailwind, TanStack Query, Playwright para verificação no navegador e Docker Compose para executar a Fase 1.

**Spec:** [Safra Clara · Da lavoura ao painel](../specs/2026-12-14-safra-clara-frontend-design.md). Ler também `AGENTS.md`, a [spec da Fase 1](../specs/2026-12-14-talhao-fase-1-design.md) e a [arquitetura](../../arquitetura.md).

## Global Constraints

- Safra Clara é a nova marca pública do caderno de campo. O lançamento fala com quem cultiva café e com os agrônomos que acompanham essas fazendas.
- `talhao_token`, os nomes dos pacotes e as rotas privadas são identificadores técnicos existentes. Cadastros, permissões, cálculos, regras de aplicação, auditoria, estoque e eventos continuam seguindo a spec da Fase 1.
- `/` serve a landing page para visitantes e usuários já autenticados. **Entrar** leva a `/login`. **Ver como funciona** leva à seção correspondente na mesma página.
- O conteúdo público não depende da API para renderizar. O hero usa foto de cafezal e a captura do painel usa dados fictícios.
- Aprovada, pendente, recusada e estados de carência têm rótulos por escrito, com cor complementar. A página funciona a 360 px, com navegação e formulários acessíveis por teclado e sem rolagem horizontal.
- Usar a stack existente, arquivos locais para os recursos visuais e commits em português. Rodar `make test` e o typecheck nas verificações.

## Review Focus

- Uma falha na API não impede acesso à apresentação em `/`. Tarefa 3, teste de rede com API bloqueada.
- Login inválido ou sessão expirada devolve feedback visível e caminho para entrar. Tarefa 1, testes de credenciais e sessão.
- A mesma fazenda segue do painel para a aplicação ou para a fila. Um ID alheio no endereço não seleciona uma fazenda fora do acesso. Tarefa 2, teste dos atalhos e do parâmetro.
- Nomes longos, motivos de pendência e botões de decisão cabem a 360 px. Tarefa 2, roteiro mobile.
- Uma aprovação em outra sessão atualiza a lista, o saldo e a carência sem recarregar. Verificação final, roteiro com duas sessões.

---

## Mapa de arquivos

| Arquivo | Responsabilidade | Tarefa |
| --- | --- | --- |
| `frontend/lib/marca.ts`, `frontend/app/layout.tsx`, `frontend/app/globals.css` | Nome da marca, metadados e base visual | 1 |
| `frontend/app/login/page.tsx`, `frontend/app/area.tsx` | Login, feedback, navegação e identidade autenticada | 1 |
| `frontend/lib/consultas.ts`, `frontend/app/caderno.tsx`, `frontend/app/produtor/aplicacoes/page.tsx` | Seleção inicial de fazenda, prioridade das rotinas e continuidade do formulário | 2 |
| `frontend/app/agronomo/painel.tsx`, `frontend/app/agronomo/aprovacoes/page.tsx` | Resumo das pendências, continuidade da seleção e apresentação dos motivos | 2 |
| `frontend/app/page.tsx`, `frontend/app/landing.css`, `frontend/public/safra-clara/cafezal.webp`, `frontend/public/safra-clara/painel.webp` | Landing page pública, fotografia e captura do produto | 3 |
| `README.md`, `docs/arquitetura.md` | Apresentação da marca, rotas públicas e roteiro atualizado | 3 |

## Tarefa 1 · Identidade, login e navegação

**Arquivos:** Criar `frontend/lib/marca.ts`. Alterar `frontend/app/layout.tsx`, `frontend/app/globals.css`, `frontend/app/login/page.tsx` e `frontend/app/area.tsx`.

**Interfaces:** Exportar `MARCA` com `nome: "Safra Clara"` e `descricao: "Caderno de campo para cafeicultura"`. Reusar `Area({ papel, children })` e o fluxo existente de `Login`, `enviar<Usuario>("/auth/login", dados)` e `/auth/me`.

- [ ] Definir o teste `login_com_identidade_e_feedback` no navegador. Asserções `await expect(page).toHaveTitle(/Safra Clara/)`, `await expect(page.getByRole("link", { name: "Voltar ao site" })).toHaveAttribute("href", "/")` e erro visível após credenciais inválidas. A 360 px, verificar que todos os controles são alcançáveis por Tab e que o documento cabe na viewport.
- [ ] Abrir `/login` na base atual e confirmar que o título ainda mostra Talhão e o link de volta ainda não existe.
- [ ] Implementar identidade compartilhada e título do aplicativo. Aplicar tokens em `globals.css` para verde profundo, creme, terra, textos, bordas, espaçamento e foco. Usar títulos serifados e texto de interface sans-serif, ambos com fontes locais ou do sistema. Aplicar ao login e à navegação privada.
- [ ] Redesenhar o login com link de volta, campos com rótulo, estado de envio e feedback anunciado. Manter os redirecionamentos por papel e a validação de sessão existentes. Na navegação privada, usar barra lateral em desktop e disposição compacta com alvos de toque no celular.
- [ ] Rodar `make up` para reconstruir o frontend, seguido de `docker compose exec -T frontend npm run typecheck` e `make test`. Com duas sessões de navegador, verificar a marca, erro de login, login de cada perfil e logout. Conferir a navegação privada em tela estreita.
- [ ] Commit `feat: aplica a identidade da Safra Clara ao acesso`.

## Tarefa 2 · Painéis e continuidade por fazenda

**Arquivos:** Alterar `frontend/lib/consultas.ts`, `frontend/app/globals.css`, `frontend/app/caderno.tsx`, `frontend/app/produtor/aplicacoes/page.tsx`, `frontend/app/agronomo/painel.tsx` e `frontend/app/agronomo/aprovacoes/page.tsx`.

**Interfaces:** `selecionarFazenda(fazendas: readonly Fazenda[], escolhida?: string, inicial?: string): string | undefined` verifica os IDs na lista recebida, com prioridade na escolha local, seguida pelo valor inicial e pela primeira fazenda autorizada. `Caderno({ area, fazendaInicial })` e `Aprovacoes({ fazendaInicial })` aceitam `fazendaInicial?: string`. `PainelResumo({ resumo, fazendaId })` aceita `fazendaId?: string` para filtrar estoque baixo e pendências na visão do produtor.

- [ ] Definir `atalhos_preservam_fazenda`. Na sessão da agrônoma, selecionar a segunda fazenda, abrir **Revisar pendências** e conferir o valor do seletor e a fila. Na sessão do produtor, selecionar sua fazenda, abrir **Nova aplicação** e conferir a mesma fazenda no formulário. Visitar as duas rotas com um `?fazenda=` inválido. O seletor recorre à primeira fazenda autorizada ou ao estado vazio.
- [ ] Definir `rotinas_cabem_no_celular`. A 360 px, usar nome de fazenda longo e verificar `document.documentElement.scrollWidth <= window.innerWidth`. Na fila, confirmar que motivos e ações estão acessíveis. No formulário, editar a dose durante a prévia e conferir que o resultado acompanha o valor mais recente.
- [ ] Executar o roteiro dos atalhos na base atual e confirmar a ausência das ações e da continuidade da seleção.
- [ ] Implementar `selecionarFazenda` com a lista de `/fazendas`. Nas duas páginas de destino, ler o parâmetro pelo `searchParams` recebido na página do App Router, aceitar apenas um valor textual e passá-lo ao componente. Gerar links filtrados para `/produtor/aplicacoes?fazenda=<id>#nova-aplicacao` e `/agronomo/aprovacoes?fazenda=<id>`. Identificar a seção do formulário com `id="nova-aplicacao"`.
- [ ] Atualizar as telas do produtor, usando **Nova aplicação** como ação principal, carência por talhão visível e alertas filtrados pela fazenda selecionada. Aplicar padrões compartilhados de títulos, listas, formulários, feedback e status a aplicações, estoque e ocorrências.
- [ ] Atualizar as telas do agrônomo. Dar destaque à contagem de pendências, ao atalho e aos motivos junto das decisões. Manter as ações na fila e aplicar a mesma apresentação aos cadastros e ao detalhe da fazenda. O sucesso, o erro 409 de saldo e o estado vazio têm texto próprio.
- [ ] Rodar `make up` para reconstruir o frontend. Rodar `docker compose exec -T frontend npm run typecheck`, `make test` e os dois roteiros no navegador. Confirmar que cadastrar, validar, salvar, aprovar e recusar continuam funcionando.
- [ ] Commit `feat: prioriza as rotinas de produtor e agrônomo`.

## Tarefa 3 · Landing page pública

**Arquivos:** Alterar `frontend/app/page.tsx`, criar `frontend/app/landing.css`, `frontend/public/safra-clara/cafezal.webp` e `frontend/public/safra-clara/painel.webp`. Atualizar `README.md` e `docs/arquitetura.md`.

**Interfaces:** `Home()` usa `MARCA`, renderiza em `/` e aponta **Ver como funciona** para `#como-funciona`. O menu e a ação de acesso apontam para `/login`. As imagens têm tamanho intrínseco e texto alternativo de acordo com seu papel. A fotografia é decorativa se a chamada ao lado já transmite toda a informação.

- [ ] Definir `landing_publica_sem_api`. Com a API bloqueada no navegador, `await expect(page.getByRole("heading", { name: "Caderno de campo para cafeicultura" })).toBeVisible()` e `await expect(page.getByRole("link", { name: "Entrar" }).first()).toHaveAttribute("href", "/login")`. Verificar que **Ver como funciona** leva à seção, inclusive por teclado. Rodar na base atual e confirmar que `/` redireciona ao login.
- [ ] Preparar uma fotografia original de cafezal brasileiro, de luz natural, em WebP. Usar um corte que comporte desktop e celular. Capturar uma tela do frontend da Tarefa 2 com uma aplicação fictícia e seu estado visível. Otimizar as duas imagens e guardar apenas os arquivos usados pela LP.
- [ ] Implementar a página com cabeçalho, primeira dobra da lavoura, seção **Como funciona** e descrição das duas rotinas. Usar captura real como demonstração e CTAs funcionais. Usar HTML e imagens locais. A fotografia tem prioridade no carregamento, e a captura abaixo da dobra pode carregar sob demanda.
- [ ] Atualizar o README com a apresentação da Safra Clara e o roteiro de visualização. Na arquitetura, registrar `/` como página pública e `/login` como acesso à área existente. Documentar a origem dos ativos visuais no README.
- [ ] Rodar `make up` para reconstruir o frontend. Rodar `docker compose exec -T frontend npm run typecheck`, `make test` e o teste de página pública com a API bloqueada. Conferir em 360 px e desktop, tanto sem sessão quanto com uma sessão ativa. Verificar as duas ações, os links do cabeçalho e o formulário acessível a partir da LP.
- [ ] Commit `feat: apresenta a Safra Clara na página inicial`.

## Verificação final

- [ ] Rodar `make up`, `make test` e `docker compose exec -T frontend npm run typecheck`. A suíte e o typecheck terminam com código 0.
- [ ] Abrir três contextos de navegador com as contas fictícias do README. O produtor registra uma aplicação pendente. A agrônoma da mesma fazenda vê e revisa o item sem recarregar. A sessão de outra fazenda continua isolada. Conferir estado, saldo, carência e histórico no frontend redesenhado.
- [ ] Conferir desktop e mobile após sair da sessão. A landing page continua pública e a rota privada exige login. Registrar o resultado no resumo da entrega com os commits e o endereço local.
