# Talhão · Fase 1 · Caderno de campo manual

**Status** · Aprovada para planejamento em 14/12/2026

## Objetivo

Em uma instalação local com dados fictícios, o produtor de café consegue registrar o que foi aplicado no talhão e entende por que um registro ficou pendente. O agrônomo acompanha as fazendas que atende e revisa esses registros. Os dois perfis veem a atualização do caderno nas telas abertas, com histórico e saldo consistentes.

A Fase 1 inclui cadastro de produtores, fazendas e talhões, catálogo de produtos para consulta, entradas de estoque, aplicações, ocorrências, fila de aprovação e painéis. Chat, ingestão e revisão de bulas, MCP, ADK, RAG, clima e deploy de produção pertencem às fases posteriores. A demonstração usa exclusivamente dados de exemplo. A interface registra e explica verificações sobre aplicações informadas pelo produtor.

## Abordagens consideradas

- **Uma spec da Fase 1, com etapas no plano.** Foi a abordagem escolhida. Mantém no mesmo documento as decisões compartilhadas entre formulário, estoque, fila e carência. O planejamento divide a implementação em entregas verificáveis.
- **Uma spec por etapa.** Permitiria aprovar e planejar cada entrega separadamente. Exigiria manter as regras compartilhadas alinhadas entre vários documentos durante a implementação.

A [arquitetura do Talhão](../../arquitetura.md) é a referência para tabelas, rotas, stack e convenções do monorepo. Ela incorpora as decisões desta spec à [documentação técnica da v1](../../referencias/Talh%C3%A3o%20documenta%C3%A7%C3%A3o%20t%C3%A9cnica%20da%20v1.md).

## Ambiente, sessão e acesso

- Docker Compose sobe PostgreSQL 17, FastAPI e Next.js 16. O backend usa Python 3.12, workspace do uv, SQLAlchemy 2.0 com psycopg 3 e Alembic. O frontend usa App Router, TypeScript, Tailwind e TanStack Query. Os serviços ativos e suas dependências são os da Fase 1.
- `make up`, `make migrate` e `make seed` preparam uma instalação limpa. O seed cria um agrônomo, dois produtores, duas fazendas, seis talhões e dez produtos. Os produtos de exemplo têm `exemplo = true` e as regras fictícias associadas cobrem aprovação, pendência e carência. O README fornece as credenciais locais de demonstração e o percurso de teste.
- O login usa Argon2 e JWT no cookie `talhao_token` com `HttpOnly` e `SameSite=Lax`. Logout remove o cookie. `/auth/me` valida a sessão e o perfil. O frontend usa `proxy.ts` para a verificação inicial do cookie, consulta `/auth/me` para validar a sessão e abre a área do perfil autenticado. A API aceita Bearer para os testes.
- O produtor acessa suas fazendas. O agrônomo acessa as fazendas sob sua responsabilidade e cadastra produtores e fazendas. Ele vê os produtores que cadastrou ou já atende, incluindo os que cadastrou e ainda não têm fazenda. `servicos.acesso` centraliza a checagem por fazenda em consultas, mutações e eventos. Sessão inválida retorna 401, papel incompatível com a ação retorna 403 e recurso fora do acesso retorna 404. Nas ações sobre um recurso de fazenda, a falta de acesso ao recurso prevalece sobre a checagem de papel.
- Toda mutação de domínio passa por `talhao_core.servicos` e grava uma linha de auditoria junto com a alteração, na mesma transação. O `Contexto` vem da sessão validada, com `origem=manual` e sem ferramenta nesta fase. Leituras e a prévia da validação não escrevem no banco.

## Fluxo de aplicação e estoque

```text
Produtor › Aplicações › Nova aplicação
Fazenda e talhão · Produto · Praga alvo · Dose por hectare · Data · Observação
Prévia › Aprovação automática ou pendência com os motivos
Salvar › Registro na lista, com status e origem Manual

Agrônomo › Aprovações › Pendência
Fazenda e talhão · Dados da aplicação · Motivos da pendência
Aprovar  |  Recusar com motivo
```

1. O produtor cadastra o talhão com área positiva, consulta produtos por nome ou ingrediente ativo e registra entradas positivas de estoque. O saldo usa a unidade cadastrada no produto, em litros ou quilos.
2. A prévia chama `POST /aplicacoes/validar`. O registro em `POST /aplicacoes` repete a validação com os dados vigentes no banco. Talhão fora do acesso retorna 404. Dados inválidos, como dose menor ou igual a zero ou data futura, retornam 422. A prévia e o registro usam as mesmas verificações e motivos.
3. A validação exige praga informada, regra para o produto e a praga na cultura café, regra revisada, dose dentro do limite da regra, número de aplicações dentro do limite quando informado e saldo suficiente para a área do talhão. Verificações dependentes da regra são feitas quando há uma regra correspondente. Os motivos aplicáveis aparecem juntos. O limite de aplicações considera registros aprovados do mesmo produto no talhão em janelas de 365 dias. Um lançamento retroativo fica pendente quando sua inclusão excede o limite em alguma janela que contém a data lançada, inclusive quando a janela contém aplicações posteriores.
4. Se a validação passar, a aplicação é aprovada e o estoque é debitado na mesma transação. Se houver motivo de pendência, o registro guarda os motivos e o saldo permanece como estava. A quantidade a debitar é a dose por hectare multiplicada pela área do talhão, na unidade do produto.
5. O agrônomo responsável vê os motivos e pode aprovar ou recusar uma pendência. Aprovar é uma decisão explícita sobre o registro e exige uma nova checagem de saldo. Com saldo insuficiente, a API retorna 409 e preserva aplicação, estoque e auditoria. Recusar exige motivo e indica lançamento inválido. A recusa fica no histórico e o motivo fica disponível no detalhe e na auditoria.
6. Uma aplicação resolvida retorna 409 ao receber nova decisão. Decisões concorrentes sobre a mesma aplicação só podem mudar seu estado uma vez. Débitos concorrentes do mesmo saldo precisam preservar quantidade não negativa, e criações concorrentes que disputam a última aplicação permitida precisam preservar o limite da aprovação automática. Falha na transação desfaz também a auditoria.

## Painéis e carência

- O produtor vê a situação dos seus talhões, pendências e estoque baixo. O agrônomo vê carência por talhão, pendências por fazenda e aplicações por origem no mês, além da visão detalhada de cada fazenda que atende. Os painéis usam o mesmo cálculo da API.
- A carência de um talhão usa a maior data entre `data_aplicacao + carencia_dias` das aplicações aprovadas e pendentes com regra correspondente. Recusas saem do cálculo. Um talhão com data futura aparece como **Em carência até [data]**.
- **Carência sem regra revisada.** Qualquer aplicação aprovada ou pendente sem regra de bula correspondente e revisada deixa a situação do talhão como **Carência indeterminada**. A aprovação do lançamento preserva essa situação enquanto faltar a regra. Ao excluir do cálculo uma aplicação recusada, o painel volta a usar os demais registros. Um talhão sem aplicação relevante aparece como **Sem aplicações para calcular carência**.
- **Estoque baixo na demonstração.** Saldos já cadastrados abaixo de 1 L ou 1 kg aparecem como baixos, incluindo saldo zerado. O alerta informa o saldo e a unidade.

## Telas e atualização em tempo real

| Área | Telas e ações |
| --- | --- |
| Comum | `/login` com e-mail e senha |
| Produtor | `/produtor` com seleção de fazenda, painel e cadastro de talhão, `/produtor/aplicacoes` com lista e formulário, `/produtor/estoque` com saldo e entrada, `/produtor/ocorrencias` com lista e registro |
| Agrônomo | `/agronomo` com painel, `/agronomo/aprovacoes` com fila e decisões, `/agronomo/fazendas/[id]` com dados da fazenda, `/agronomo/produtores` com cadastro de produtor e fazenda |

Aplicações e ocorrências geram `NOTIFY` no canal `talhao_eventos` após a transação confirmar. `/eventos` repassa cada evento por SSE para sessões com acesso à fazenda. O frontend usa TanStack Query para atualizar as consultas afetadas. A aprovação feita pelo agrônomo atualiza também o saldo e a carência nas telas abertas. Entradas manuais atualizam o estoque e o painel da tela que as registrou ao concluir a requisição.

## Critérios de aceitação

| Cenário | Resultado observável |
| --- | --- |
| Instalação limpa | `make up`, `make migrate` e `make seed` deixam `/health` saudável e a tela de login acessível com as credenciais de exemplo. |
| Login e acesso | Os dois perfis entram nas áreas corretas. Logout e token expirado encerram o acesso. Um produtor recebe 404 ao tentar acessar fazenda ou talhão do outro, sem receber eventos dessa fazenda. |
| Operação da fazenda | O agrônomo cadastra produtor e fazenda. O produtor cadastra talhão, soma uma entrada ao estoque e registra uma ocorrência. As alterações aparecem nas listas e nas auditorias correspondentes. |
| Aplicação aprovada | Com regra revisada, limites atendidos e saldo suficiente, a prévia indica aprovação e o registro aparece como aprovado e manual. O débito corresponde à área do talhão e fica auditado na mesma transação. |
| Aplicação pendente | Dose acima do limite, praga fora da bula, regra sem revisão e demais verificações malsucedidas são cobertas nos testes. A interface exibe os motivos antes de salvar. O registro pendente aparece na fila sem alterar o saldo. |
| Revisão | Aprovar com saldo baixa uma vez. Aprovar sem saldo retorna 409 com o registro pendente intacto. Recusar exige motivo, preserva o saldo e retira a aplicação do cálculo de carência. Tentativas simultâneas preservam saldo e estado consistentes. |
| Carência | O painel usa a maior data entre os registros pertinentes. Um teste com datas fixas valida o cálculo, outro cobre uma aplicação pendente sem regra revisada e outro cobre a retirada de uma aplicação recusada. |
| Duas telas abertas | Um produtor registra uma aplicação e a aba do agrônomo da mesma fazenda mostra a alteração sem recarregar. A aprovação atualiza status, saldo e painel nas telas abertas. Um usuário de outra fazenda permanece sem receber esses eventos. |
| Testes | `make test` passa com PostgreSQL e verifica autenticação, isolamento, regras de serviço, auditoria e transações. O percurso no navegador verifica o formulário, a fila e o SSE. |

## Decisões deixadas para o planejamento

O plano ordena as entregas, define os arquivos e testes de cada uma e escolhe a implementação da consistência transacional, da exibição de erros do formulário e da invalidação do cache. A distribuição visual das telas e a composição dos dados fictícios ficam com a implementação, desde que cubram os fluxos e critérios desta spec.
