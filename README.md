# Talhão

Caderno de campo para produtores de café.

## Executar localmente

Com Docker Desktop ativo e GNU Make disponível, copie `.env.example` para `.env`. No PowerShell, use `Copy-Item .env.example .env` em uma instalação nova. Preencha `JWT_SECRET` com um valor local aleatório.

```text
make up
make migrate
make seed
make test
```

O app abre em http://localhost:3000 e a saúde da API está em http://localhost:8000/health.

## Demonstração

| Perfil | E-mail |
| --- | --- |
| Agrônoma | `agronomo@talhao.test` |
| Produtor da Boa Vista | `produtor1@talhao.test` |
| Produtora do Monte Verde | `produtor2@talhao.test` |

A senha dos três usuários fictícios é `Talhao-demo-2026`. Os produtos e as regras do seed são fictícios.

1. Abra uma janela com o produtor da Boa Vista e outra sessão de navegador com a agrônoma. No perfil do produtor, abra **Aplicações**. No da agrônoma, abra **Aprovações** e selecione **Boa Vista**.
2. No formulário, selecione **Talhão 1**, **Produto fictício 01**, informe **ferrugem**, dose fictícia **0,8** e a data de hoje. A prévia mostra a pendência. Ao salvar, o registro aparece na fila da outra sessão sem recarregar a página.
3. Aprove o registro. O produtor vê o status aprovado e a tela **Estoque** mostra o consumo de 1,6 L do saldo fictício. A visão geral indica a situação de carência do talhão.
4. Registre outra aplicação com uma praga fictícia fora da regra. Confira **Carência indeterminada** na visão geral e, na fila, recuse o lançamento informando que se trata de um registro inválido. O histórico mostra o motivo da recusa.
5. Na sessão da produtora do Monte Verde, confira que a lista de fazendas contém apenas **Monte Verde**. Na sessão da agrônoma, use **Produtores e fazendas** para cadastrar um produtor e a primeira fazenda dele.

Para conferir os tipos do frontend, rode `docker compose exec -T frontend npm run typecheck`.

Consulte a [arquitetura](docs/arquitetura.md) para as decisões do projeto.
