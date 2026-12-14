# Safra Clara

Caderno de campo para agricultura. Produtores planejam aplicações, registram a execução e acompanham a carência por talhão. Agrônomos revisam os planos das fazendas atendidas.

## Executar localmente

Com Docker Desktop ativo e GNU Make disponível, copie `.env.example` para `.env`. No PowerShell, use `Copy-Item .env.example .env` em uma instalação nova. Preencha `JWT_SECRET` com um valor local aleatório.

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
3. Selecione **Aprovar planejamento**. O produtor vê **Autorizada** e o saldo continua igual. Depois, em **Registrar execução**, confirme a data efetiva. A tela **Estoque** registra o consumo fictício e a visão geral atualiza a carência.
4. Para consultar referências, selecione um talhão de milho e pesquise **Cercosporiose**. Escolha **Priori Xtra** e abra **Consultar referência de bula** para ver o alvo e o link à fonte. Use os produtos fictícios para ensaiar aprovação e execução com o estoque de exemplo.
5. Na sessão da produtora do Monte Verde, confira que a lista de fazendas contém apenas **Monte Verde**. Na sessão da agrônoma, use **Produtores e fazendas** para cadastrar um produtor e a primeira fazenda dele.

Para conferir os tipos do frontend, rode `docker compose exec -T frontend npm run typecheck`.

### Pedidos de interesse

No `.env`, configure `AGRONOMO_INTERESSES_EMAIL=agronomo@talhao.test` para direcionar os pedidos à agrônoma de demonstração. A instalação precisa de uma conta ativa com perfil de agrônomo. Rode `make up` para carregar a configuração e `make migrate` para garantir que a tabela existe. Use `make seed` se as contas de demonstração ainda precisarem ser cadastradas.

1. Na [página inicial](http://localhost:3000/#interesse), abra **Tenho interesse** e envie um nome, WhatsApp com DDD, município e UF de teste.
2. Entre com a agrônoma e abra [Interessados](http://localhost:3000/agronomo/interesses). O pedido aparece como **Novo** com o município e a UF, e a visão geral mostra a contagem de novos pedidos.
3. **Abrir WhatsApp** leva à conversa. Depois que o contato acontecer, use **Marcar como contatado** para registrar a data e atualizar a contagem. Na demonstração, confira o destino do link usando dados fictícios.

### Catálogo de referência

O catálogo registra produtos e alvos com dados publicados em bula. Ele informa a dose de referência com a unidade original, o intervalo de segurança e a página consultada. Para aprovar um plano com produto real, o responsável deve conferir a bula completa e o receituário agronômico. Consulte o registro e as condições atuais no [AGROFIT](https://www.gov.br/pt-br/servicos/apresentar-documentos-e-consultar-registros-de-agrotoxicos-no-agrofit).

- [Priori Xtra · bula de 15/01/2026](https://www.adapar.pr.gov.br/sites/adapar/files/documento/2026-06/priori_xtra.pdf)
- [Priori Top · bula de 19/05/2026](https://www.adapar.pr.gov.br/sites/adapar/files/documento/2026-09/priori_top.pdf)
- [Karate Zeon 50 CS · bula do fabricante](https://www.syngenta.com.br/sites/g/files/kgtney466/files/media/document/2026/05/29/KARATE%20ZEON%2050%20CS_Bula%20Completa_HARMONIZA%C3%87%C3%83O_28.05.2025.pdf)

O [cafezal](frontend/public/safra-clara/cafezal.webp) é uma imagem original criada para a apresentação, com referência à paisagem cafeeira do sul de Minas Gerais. A [captura do painel](frontend/public/safra-clara/painel.webp) vem da interface local com dados de demonstração.

Consulte a [arquitetura](docs/arquitetura.md) para as decisões do projeto.
