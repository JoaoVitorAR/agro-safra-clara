# Safra Clara

**Da lavoura ao painel.**

Caderno de campo para agricultura. Produtores planejam aplicações por talhão, registram a execução, acompanham a carência e controlam o estoque. Agrônomos revisam os planos das fazendas atendidas e recebem pedidos de interesse enviados pela página inicial.

## Executar localmente

Com Docker Desktop ativo e GNU Make disponível, copie `.env.example` para `.env`. No PowerShell, use `Copy-Item .env.example .env` em uma instalação nova. Preencha `JWT_SECRET` com um valor local aleatório.

Para testar o formulário de interesse com a agrônoma de demonstração, defina `AGRONOMO_INTERESSES_EMAIL=agronomo@talhao.test` antes de subir a API.

```text
make up
make migrate
make seed
make test
```

A página pública abre em [localhost:3000](http://localhost:3000). Use **Entrar** ou abra [localhost:3000/login](http://localhost:3000/login) para acessar o caderno. A saúde da API está em [localhost:8000/health](http://localhost:8000/health).

`make up` atualiza as imagens e deixa os serviços em segundo plano. Banco, API e frontend voltam quando o Docker inicia, desde que não tenham sido parados manualmente.

## Demonstração

| Perfil | E-mail |
| --- | --- |
| Agrônoma | `agronomo@talhao.test` |
| Produtor da Boa Vista, café e milho | `produtor1@talhao.test` |
| Produtora do Monte Verde, soja e cana-de-açúcar | `produtor2@talhao.test` |

A senha dos três usuários fictícios é `Talhao-demo-2026`. Cada fazenda começa com dois talhões e dois produtos fictícios no estoque, um para cada cultura. Ao reaplicar `make seed`, os exemplos antigos sem uso dão lugar a essa configuração. Talhões cadastrados, históricos e saldos movimentados são preservados.

1. Abra uma janela com o produtor da Boa Vista e outra sessão com a agrônoma. No painel do produtor, abra **Planejar aplicação**. No painel da agrônoma, selecione **Boa Vista** e abra **Revisar pendências**.
2. Escolha **Talhão 1**, **Produto fictício 01**, alvo **ferrugem**, dose fictícia **0,5** e a data de hoje. Envie para revisão. O plano aparece na outra sessão sem recarregar.
3. Selecione **Aprovar planejamento**. No histórico do produtor, expanda a aplicação **Autorizada**, abra **Registrar execução** e confirme a data efetiva. A execução baixa o estoque fictício e atualiza a carência.
4. Para consultar referências, selecione um talhão de milho e pesquise **Cercosporiose**. Escolha **Priori Xtra** e abra **Consultar referência de bula** para ver o alvo e o link à fonte. Use os produtos fictícios para ensaiar aprovação e execução com o estoque de exemplo.
5. Na sessão da produtora do Monte Verde, confira que a lista de fazendas contém apenas **Monte Verde**. Na sessão da agrônoma, use **Produtores e fazendas** para cadastrar um produtor e a primeira fazenda dele.
6. Em **Estoque**, use **Alterar quantidade** para corrigir um saldo ou **Excluir** para retirar o produto do estoque da fazenda. O histórico de aplicações mantém o registro dos produtos usados.

Para conferir os tipos do frontend, rode `docker compose exec -T frontend npm run typecheck`.

### Pedidos de interesse

A configuração `AGRONOMO_INTERESSES_EMAIL` aponta para a conta ativa responsável por receber novos pedidos. Ao alterar o e-mail no `.env`, rode `make up` para recarregar a API.

1. Na [página inicial](http://localhost:3000/#interesse), abra **Tenho interesse** e envie um nome, WhatsApp com DDD, município e UF de teste.
2. Entre com a agrônoma e abra [Interessados](http://localhost:3000/agronomo/interesses). O pedido aparece como **Novo** com o município e a UF, e a visão geral mostra a contagem de novos pedidos.
3. **Abrir WhatsApp** leva à conversa. Depois que o contato acontecer, use **Marcar como contatado** para registrar a data e atualizar a contagem. Na demonstração, confira o destino do link usando dados fictícios.

### Catálogo de referência

O catálogo registra produtos e alvos com dados publicados em bula. Ele informa a dose de referência com a unidade original, o intervalo de segurança e a página consultada. Para aprovar um plano com produto real, o responsável deve conferir a bula completa e o receituário agronômico. Consulte o registro e as condições atuais no [AGROFIT](https://www.gov.br/pt-br/servicos/apresentar-documentos-e-consultar-registros-de-agrotoxicos-no-agrofit).

- [Priori Xtra · bula de 15/01/2026](https://www.adapar.pr.gov.br/sites/adapar/files/documento/2026-06/priori_xtra.pdf)
- [Priori Top · bula de 19/05/2026](https://www.adapar.pr.gov.br/sites/adapar/files/documento/2026-09/priori_top.pdf)
- [Karate Zeon 50 CS · bula do fabricante](https://www.syngenta.com.br/sites/g/files/kgtney466/files/media/document/2026/05/29/KARATE%20ZEON%2050%20CS_Bula%20Completa_HARMONIZA%C3%87%C3%83O_28.05.2025.pdf)

O [cafezal](frontend/public/safra-clara/cafezal.webp) é uma imagem original criada para a apresentação, com referência à paisagem cafeeira do sul de Minas Gerais. A [captura do painel](frontend/public/safra-clara/painel.webp) vem da interface local com dados de demonstração.

## Estrutura e documentação

| Diretório | Conteúdo |
| --- | --- |
| [`backend/`](backend/) | API FastAPI, serviços em Python, migrações Alembic e testes com PostgreSQL |
| [`frontend/`](frontend/) | Landing page e áreas de produtor e agrônomo em Next.js e TypeScript |
| [`docs/`](docs/) | Arquitetura, referências da v1, specs e planos |

- [Arquitetura e roteiro das fases](docs/arquitetura.md)
- [Documentação técnica original da v1](docs/referencias/Talh%C3%A3o%20documenta%C3%A7%C3%A3o%20t%C3%A9cnica%20da%20v1.md) · [PDF](docs/referencias/Talh%C3%A3o%20documenta%C3%A7%C3%A3o%20t%C3%A9cnica%20da%20v1.pdf)
- [Diagrama da arquitetura v1](docs/referencias/Talh%C3%A3o%20arquitetura%20v1.png) · [Diagrama de agentes, MCP e A2A](docs/referencias/arquitetura_talhao_agentes_mcp_a2a.png)

## Próxima fase

A Fase 1 está disponível no Docker. A primeira entrega da Fase 2 é um chat de consulta com ferramentas MCP de leitura e respostas sobre bulas que indiquem a fonte e a página. Depois vem o envio de planejamentos pelo chat para a fila de revisão do agrônomo.
