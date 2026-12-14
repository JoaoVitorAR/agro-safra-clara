# Safra Clara · Da lavoura ao painel

**Status** · Aprovada para planejamento em 14/12/2026

## O que muda para quem usa

Safra Clara é a nova marca pública do caderno de campo. O lançamento fala com quem cultiva café e com os agrônomos que acompanham essas fazendas. A marca pode atender outras culturas no futuro. A página inicial apresenta o produto, o login leva à área do perfil autenticado e o painel põe as tarefas recorrentes em primeiro plano.

A atualização cobre a página pública, o login e as telas internas da Fase 1. Cadastros, permissões, cálculos, regras de aplicação, auditoria, estoque e eventos continuam seguindo a [spec da Fase 1](2026-12-14-talhao-fase-1-design.md) e a [arquitetura](../../arquitetura.md). `talhao_token`, os nomes dos pacotes e as rotas privadas são identificadores técnicos existentes. A marca aparece no site, nos títulos das páginas e na documentação de apresentação.

## Abordagens consideradas

- **Da lavoura ao painel**, a direção escolhida. A primeira dobra usa uma fotografia de cafezal e explica em uma frase o que a Safra Clara faz. Na sequência, uma imagem da aplicação liga a apresentação às rotinas do produtor e do agrônomo.
- **Painel em primeiro plano.** A primeira dobra abriria com uma captura do produto e a fotografia entraria nas seções seguintes. A ferramenta ficaria visível de imediato e o contexto da lavoura apareceria mais adiante.

A referência [Agro Website Template](https://www.figma.com/community/file/1346715348473900771/agro-website-template) orienta o peso da fotografia e o contraste entre verde e fundo claro. O [artefato do Claude](https://claude.ai/artifact/Bt1hQJp1AZ1SY292J4LHhM) exigiu login quando consultado. O desenho da Safra Clara parte do conteúdo e dos fluxos do produto.

## Identidade visual

- Fundo creme, verde profundo para navegação e ações principais e tons de terra como apoio. Aprovada, pendente, recusada e estados de carência têm rótulos por escrito, com cor complementar.
- Títulos públicos em serifada editorial e textos de interface em sans-serif legível. Na área interna, cabeçalhos, tabelas e formulários usam uma hierarquia enxuta, com ênfase em ação, status e data.
- Fotografia ampla e realista de uma lavoura de café, com luz natural, no hero. A seção de produto usa uma captura da interface da Safra Clara com dados fictícios. O texto e os botões da landing page ficam em HTML, com contraste e recorte adequados em desktop e celular.

## Página pública

`/` serve a landing page para visitantes e usuários já autenticados. **Entrar** leva a `/login`. **Ver como funciona** leva à seção correspondente na mesma página. A página usa a marca Safra Clara e descreve as operações disponíveis na Fase 1.

```text
Safra Clara                         Como funciona · Entrar

Caderno de campo para cafeicultura
Registre aplicações, acompanhe a carência por talhão
e envie pendências para a revisão do agrônomo.

[Ver como funciona]  [Entrar]       Fotografia do cafezal

Como funciona                       Captura da interface
Registre a aplicação → Confira a prévia → Revise a pendência

Para produtores                     Para agrônomos
Talhões, carência, estoque           Fazendas atendidas, motivos
e ocorrências da fazenda            da pendência e decisões
```

- **Primeira dobra.** Cabeçalho com marca, navegação para a explicação e acesso ao sistema. No celular, o título e as ações vêm antes da fotografia.
- **Como funciona.** O produtor registra o que foi aplicado. A prévia mostra quando o registro fica pendente e por quê. O agrônomo responsável revisa a pendência. A captura do produto mostra um registro e seu status com dados fictícios.
- **Para quem usa.** Explicar em linguagem direta as tarefas de cada perfil e oferecer acesso ao login. Produtos, telas e afirmações da LP correspondem aos recursos disponíveis.

## Login e navegação autenticada

- `/login` exibe a marca, um link **Voltar ao site**, os campos **E-mail** e **Senha** e o botão **Entrar**. Exibe feedback visível de envio e erro. O conteúdo institucional é breve para manter o formulário em primeiro plano.
- O produtor segue para `/produtor` e o agrônomo para `/agronomo` conforme a sessão. O guard atual continua verificando o acesso às áreas privadas. O login oferece o mesmo formulário aos dois perfis.
- Desktop usa navegação lateral e área principal ampla. Em telas estreitas, a navegação vira uma barra compacta com opções acessíveis por toque. A fazenda ativa aparece junto ao título nas telas que dependem dela.

## Painéis e telas de trabalho

| Área | Hierarquia proposta |
| --- | --- |
| Produtor · visão geral | Seletor de fazenda, ação **Nova aplicação**, carência por talhão, pendências e alertas de estoque da fazenda selecionada. A ação abre o formulário de aplicação com a fazenda do painel selecionada. |
| Produtor · aplicações | Formulário e histórico. A prévia exibe a decisão e os motivos antes de salvar. No celular, o formulário vem primeiro. Data, status e talhão ficam visíveis no histórico. |
| Produtor · estoque e ocorrências | Saldo por produto com unidade e entradas. Ocorrências mostram talhão, praga, severidade e data. Formulário e lista ficam na mesma tela. |
| Agrônomo · visão geral | Contagem de pendências em destaque e atalho **Revisar pendências** para abrir `/agronomo/aprovacoes` com a mesma fazenda selecionada. O painel também mostra carência por talhão, atalhos às fazendas e a contagem por origem. As decisões ficam na tela de aprovações. |
| Agrônomo · aprovações | Fazenda, talhão, produto, data e motivos próximos às ações de aprovação e recusa. Feedback permanece no item que recebeu a decisão ou o erro. |
| Agrônomo · produtores e fazendas | Cadastros e listas com a mesma estrutura de títulos, campos e estados. A página de detalhe mantém o histórico da fazenda, a carência, o estoque e as ocorrências. |

## Como verificar

- Um visitante abre `/` em desktop e em tela de 360 px e consegue entender o produto, usar **Ver como funciona** e chegar ao formulário por **Entrar**. O conteúdo público não depende da API para renderizar.
- O formulário de acesso funciona por teclado. Erros e carregamento são anunciáveis. Após autenticação, cada perfil chega ao painel correto e consegue sair.
- O produtor escolhe uma fazenda e abre **Nova aplicação** diretamente do painel. A mesma fazenda permanece selecionada no formulário. A prévia aparece antes de salvar e o histórico mantém os status e motivos.
- A agrônoma encontra uma pendência e vê os motivos junto às decisões. A decisão atualiza a outra sessão, e as telas continuam exibindo saldos e carência coerentes.
- Em celular e desktop, navegação e formulários funcionam sem rolagem horizontal na página, com foco visível e controles acessíveis. Imagens têm dimensões reservadas para evitar deslocamento de layout.
- O typecheck, `make test` e o roteiro com duas sessões verificam que a atualização visual preserva os fluxos da Fase 1.

## Escolhas de implementação

O planejamento define famílias tipográficas, componentes compartilhados, estrutura exata da navegação móvel, enquadramentos da foto e captura da interface. Os termos de domínio e a navegação existente orientam o texto dos formulários. A revisão visual se concentra na primeira dobra da LP e no acesso às tarefas mais frequentes em telas estreitas.
