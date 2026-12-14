# Safra Clara · Formulário de interesse

**Status** · Proposta para revisão

## Objetivo

Um produtor que conhece a Safra Clara pela página inicial pode deixar seu contato e receber retorno de um agrônomo. O agrônomo responsável encontra as solicitações na sua área, abre a conversa no WhatsApp e registra o contato quando falar com o produtor.

O pedido de interesse antecede o cadastro. Se a conversa avançar, o agrônomo usa o fluxo existente de cadastro de produtor e fazenda. A confirmação do formulário informa que o contato foi recebido.

## Onde entra

Na landing page, o botão **Tenho interesse** leva à seção `#interesse`. **Entrar** continua sendo o caminho para quem já tem conta. Um formulário diretamente na landing page é a proposta para a primeira entrega. Ele permite ao visitante entender o produto e deixar o contato na mesma página. Uma página dedicada a pedidos de contato faria sentido se a conversa inicial passasse a exigir mais informações.

```text
Quer conhecer a Safra Clara na sua fazenda?

Seu nome          [                         ]
WhatsApp com DDD  [                         ]

O agrônomo responsável usará seu número para falar sobre a Safra Clara.

[Enviar interesse]
```

- O formulário pede nome e WhatsApp com DDD. O nome tem de 2 a 120 caracteres após remover espaços nas pontas. O telefone aceita números brasileiros com 10 ou 11 dígitos, com ou sem prefixo `+55` e formatação comum. O servidor normaliza o telefone para dígitos com código do país.
- Enquanto envia, o botão indica o andamento e bloqueia um novo clique. O sucesso informa **Recebemos seu interesse. O agrônomo responsável poderá falar com você pelo WhatsApp.** Uma falha mostra orientação e mantém os campos para nova tentativa. O estado de envio e a confirmação são anunciados por leitores de tela.
- A landing page continua legível e navegável em desktop e a 360 px. O conteúdo público é renderizado com os recursos locais da página. O formulário chama a API somente quando o visitante envia os dados.

## Quem recebe e como atende

O primeiro fluxo usa **um agrônomo responsável por receber novos interesses**. A instalação define `AGRONOMO_INTERESSES_EMAIL` na API. No ambiente de demonstração, o responsável pode ser `agronomo@talhao.test`. O serviço usa essa conta somente se ela estiver ativa e tiver o perfil `agronomo`.

- Cada interesse guarda o ID do responsável na criação. Ajustar a configuração encaminha novos pedidos ao novo responsável. Os pedidos existentes ficam com quem os recebeu.
- A tela `/agronomo/interesses` mostra nome, telefone, data e estado. O painel da pessoa responsável exibe a contagem de pedidos **Novos** e um atalho para a lista. Os novos aparecem primeiro, do mais recente ao mais antigo.
- **Abrir WhatsApp** abre a conversa. Depois de falar com o produtor, o agrônomo usa **Marcar como contatado**. O sistema guarda a data da mudança. Abrir a conversa mantém o estado atual até essa confirmação explícita. O link segue o [formato de conversa direta do WhatsApp](https://faq.whatsapp.com/5913398998672934/).
- O pedido é visível somente ao agrônomo atribuído. Produtores recebem `403` ao tentar abrir a fila da API. Um agrônomo recebe `404` ao tentar alterar um pedido atribuído a outra pessoa. A lista pública se limita ao formulário e à confirmação de envio.

## Dados e comportamento da API

- A tabela `interesses` guarda `id`, `nome`, `whatsapp`, `agronomo_id`, `status`, `criado_em` e `contatado_em`. Estados válidos são `novo` e `contatado`.
- `POST /interesses` é público e recebe `{ nome, whatsapp }`. A resposta `202` tem uma confirmação genérica e serve também para um reenvio equivalente que já está na fila. `422` corresponde a dados inválidos. `503` significa que a captação está temporariamente indisponível, por exemplo, quando a conta responsável ainda não foi configurada.
- `GET /interesses` devolve os pedidos atribuídos ao agrônomo autenticado. `POST /interesses/{id}/contatar` marca o pedido como contatado. Repetir a operação devolve o mesmo registro e preserva a data e a auditoria originais.
- O telefone normalizado pode ter um único pedido `novo` para o mesmo responsável. Depois que o pedido é marcado como contatado, o produtor pode demonstrar interesse novamente e abrir um novo pedido.
- As escritas passam pela camada de serviço e são auditadas na mesma transação. A auditoria guarda o identificador, o estado e o responsável. Nome e telefone ficam no registro de interesse.

## Critérios de aceitação

| Cenário | Resultado observável |
| --- | --- |
| Visitante envia um contato válido | Vê a confirmação na landing page. O pedido aparece como **Novo** para o agrônomo atribuído. |
| Formatos equivalentes ou clique repetido | Retornam a mesma confirmação pública e resultam em um único pedido novo e uma única criação na auditoria. |
| API indisponível ou dados inválidos | A mensagem explica a falha e os valores continuam no formulário. |
| Agrônomo abre o WhatsApp | O botão aponta para o número correto. O pedido continua **Novo** até o agrônomo registrar o contato. |
| Agrônomo registra contato | A fila mostra **Contatado** e a data. A contagem de novos é atualizada. |
| Outra sessão tenta ler ou alterar | A API aplica as regras de papel e titularidade. A outra conta de agrônomo vê apenas os próprios pedidos. |
| Produtor volta depois de um contato | Um novo envio cria outro pedido **Novo**. |
