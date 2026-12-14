# Safra Clara · Documentação técnica da v1

## Visão geral

A Safra Clara é um caderno de campo para agricultura. Na Fase 1, o produtor planeja uma aplicação, o agrônomo revisa e o produtor confirma a execução. O chat está previsto para a Fase 2. O quadro técnico da versão inicial está em [Talhão arquitetura v1](referencias/Talh%C3%A3o%20arquitetura%20v1.png). As specs [da Fase 1](superpowers/specs/2026-12-14-talhao-fase-1-design.md) e [do frontend](superpowers/specs/2026-12-14-safra-clara-frontend-design.md) registram o desenho original. O fluxo vigente está descrito abaixo.

O agente nunca recomenda dose: ele só confere o que foi feito ou planejado contra a bula, e a decisão em caso de dúvida é do agrônomo.

### Perfis

| Perfil | Papel no sistema | O que faz |
| --- | --- | --- |
| produtor | usuário | cadastra talhões e estoque, registra aplicações e ocorrências, conversa com o agente |
| agronomo | admin | vê as fazendas que atende, aprova ou recusa pendências, revisa as regras extraídas das bulas, cadastra produtores |

### Decisões da v1

| Tema | Decisão | Motivo |
| --- | --- | --- |
| Modelo de linguagem | Gemini pela API do AI Studio | chave gratuita para começar; o ADK já integra |
| Embeddings | locais, com sentence-transformers | o RAG roda sem custo por chamada |
| RAG das bulas | índice FAISS em arquivo, somado a BM25 | as bulas são públicas e só de leitura |
| Dados do app | PostgreSQL 17 | transações, chaves estrangeiras e LISTEN/NOTIFY |
| Backend | FastAPI, um só para o front e para os agentes | formulário e MCP passam pelas mesmas regras |
| Front | Next.js com App Router | rotas separadas por perfil |
| Login | próprio, com JWT em cookie httpOnly | simples, e o cookie também autentica o SSE |
| Isolamento entre fazendas | no código, pela camada de serviço | RLS fica para a v2 |
| Agentes | Google ADK; agente de clima em LangGraph via A2A | mostra dois frameworks conversando |

## Arquitetura

O formulário e os agentes entram pela mesma API e gravam pela mesma camada de serviço, então as regras valem igual para os dois. As bulas ficam fora do banco, num índice FAISS com BM25.

![Diagrama da arquitetura da v1](referencias/Talh%C3%A3o%20arquitetura%20v1.png)

1. **Caminho manual:** formulário, API, camada de serviço, Postgres.
2. **Caminho do agente:** chat, API, orquestrador, agente de registro, servidor MCP, camada de serviço, Postgres.

Nos dois casos o Postgres dispara um `NOTIFY` quando a transação confirma, a API repassa por SSE e a tela de quem tem acesso àquela fazenda atualiza sozinha.

## Estrutura do repositório

O projeto é um monorepo. As regras de negócio ficam num único pacote, `talhao_core`, que a API e o servidor MCP importam. Nenhum dos dois escreve no banco por conta própria: toda escrita passa por `talhao_core.servicos`.

```text
talhao/
├── CLAUDE.md                     instruções para o Claude Code
├── README.md
├── docker-compose.yml
├── .env.example
├── Makefile                      up, migrate, seed, test, ingest
├── docs/
│   └── arquitetura.md            esta doc exportada em Markdown
├── backend/
│   ├── pyproject.toml            workspace do uv
│   ├── Dockerfile
│   ├── alembic.ini
│   ├── migrations/               migrações do Alembic
│   ├── core/talhao_core/         regras de negócio, usadas pela API e pelo MCP
│   │   ├── config.py             variáveis de ambiente (pydantic-settings)
│   │   ├── db.py                 engine e sessão do SQLAlchemy
│   │   ├── modelos.py            tabelas em SQLAlchemy 2.0
│   │   ├── esquemas.py           entrada e saída em Pydantic
│   │   ├── seguranca.py          hash de senha e JWT
│   │   ├── auditoria.py
│   │   └── servicos/
│   │       ├── acesso.py         quem pode ver qual fazenda
│   │       ├── talhoes.py
│   │       ├── estoque.py
│   │       ├── aplicacoes.py     validar, registrar, aprovar, recusar
│   │       ├── ocorrencias.py
│   │       └── carencia.py
│   ├── api/talhao_api/
│   │   ├── main.py
│   │   ├── deps.py               usuário atual e checagem de papel
│   │   ├── eventos.py            LISTEN/NOTIFY para SSE
│   │   └── rotas/                auth, usuarios, fazendas, produtos, estoque,
│   │                             aplicacoes, ocorrencias, dashboard, chat
│   ├── mcp_server/talhao_mcp/
│   │   └── servidor.py           FastMCP com as tools do caderno
│   ├── agentes/talhao_agentes/
│   │   ├── orquestrador.py
│   │   ├── registro.py
│   │   ├── bulas.py
│   │   └── callbacks.py          injeta usuário e fazenda nas tools
│   ├── rag/talhao_rag/
│   │   ├── ingestao.py           PDF vira regras_bula e chunks
│   │   ├── indice.py             monta FAISS e BM25
│   │   └── busca.py              busca híbrida com RRF
│   ├── scripts/seed.py           dados de exemplo
│   └── tests/
├── clima_a2a/                    agente de clima em LangGraph (fase 3)
├── frontend/                     Next.js
│   ├── app/
│   │   ├── login/
│   │   ├── produtor/
│   │   └── agronomo/
│   ├── lib/api.ts
│   ├── lib/eventos.ts
│   └── proxy.ts
└── dados/
    ├── bulas/                    PDFs das bulas (fora do git)
    └── indice/                   índice FAISS gerado (fora do git)
```

Nomes de domínio ficam em português (tabelas, serviços, rotas), e termos de framework ficam como o framework escreve.

## Docker e ambiente

Um `docker compose up` sobe o banco, a API e o front da fase 1. O exemplo abaixo também mostra o perfil `agentes`, que entra junto com o servidor MCP na fase 2. O agente de clima entra na fase 3.

O Compose local usa `restart: unless-stopped` para o banco, a API e o frontend. Os serviços voltam quando o Docker inicia, desde que não tenham sido parados manualmente.

| Serviço | Porta | Fase | O que roda |
| --- | --- | --- | --- |
| db | 5432 | 1 | PostgreSQL 17 |
| api | 8000 | 1 | FastAPI; na fase 2 também roda os agentes ADK |
| frontend | 3000 | 1 | Next.js em modo dev |
| mcp | 8001 | 2 | servidor MCP com FastMCP, transporte Streamable HTTP |
| clima | 8002 | 3 | agente de clima em LangGraph, exposto via A2A |

### docker-compose.yml

```yaml
services:
  db:
    image: postgres:17-alpine
    environment:
      POSTGRES_DB: talhao
      POSTGRES_USER: talhao
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
    ports: ["5432:5432"]
    volumes: ["pgdata:/var/lib/postgresql/data"]
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U talhao -d talhao"]
      interval: 5s
      retries: 10

  api:
    build: ./backend
    command: uv run --package talhao-api uvicorn talhao_api.main:app --host 0.0.0.0 --port 8000 --reload
    env_file: .env
    ports: ["8000:8000"]
    volumes: ["./backend:/app", "./dados:/dados"]
    depends_on:
      db: { condition: service_healthy }

  mcp:
    build: ./backend
    command: uv run --package talhao-mcp python -m talhao_mcp.servidor
    env_file: .env
    ports: ["8001:8001"]
    depends_on:
      db: { condition: service_healthy }
    profiles: ["agentes"]

  frontend:
    build: ./frontend
    command: npm run dev
    environment:
      NEXT_PUBLIC_API_URL: http://localhost:8000
    ports: ["3000:3000"]
    volumes: ["./frontend:/app", "/app/node_modules"]
    depends_on: [api]

volumes:
  pgdata:
```

### .env.example

```bash
# fase 1
POSTGRES_PASSWORD=talhao
DATABASE_URL=postgresql+psycopg://talhao:talhao@db:5432/talhao
JWT_SECRET=troque-por-uma-string-longa-e-aleatoria
JWT_EXPIRA_HORAS=8
CORS_ORIGENS=http://localhost:3000
COOKIE_SECURE=false
AGRONOMO_INTERESSES_EMAIL=

# fase 2
GOOGLE_API_KEY=
GOOGLE_GENAI_USE_VERTEXAI=FALSE
GEMINI_MODELO=gemini-flash-latest
MCP_URL=http://mcp:8001/mcp
MCP_TOKEN_SERVICO=troque-tambem
EMBEDDINGS_MODELO=intfloat/multilingual-e5-base
INDICE_DIR=/dados/indice

# fase 3
CLIMA_A2A_URL=http://clima:8002
```

### Comandos do Makefile

| Comando | O que faz |
| --- | --- |
| `make up` | `docker compose up -d --build --wait` |
| `make migrate` | roda `alembic upgrade head` dentro da api |
| `make seed` | cria duas fazendas de demonstração com duas culturas e dois produtos em estoque por fazenda e carrega referências de 3 produtos reais |
| `make test` | roda o pytest dentro da api |
| `make agentes` | sobe também o servidor MCP (`--profile agentes`) |
| `make ingest` | lê os PDFs de `dados/bulas` e gera o índice e as regras |

O seed mantém os produtos de demonstração com `exemplo = true` e as referências oficiais com `exemplo = false`. A Boa Vista tem café e milho, e a Monte Verde tem soja e cana-de-açúcar. Cada cultura tem um talhão e um produto fictício no estoque inicial. Em volumes da configuração anterior, a reaplicação retira apenas os talhões de exemplo extras que ainda têm os dados originais e estão sem aplicações ou ocorrências, e o estoque fictício extra sem alteração de saldo, entrada ou aplicação associada. Cada retirada é auditada. Talhões cadastrados, histórico e saldos movimentados são preservados.

As referências têm fonte, página, alvo, apresentação da dose e carência. Os limites por safra ou ciclo aparecem em texto, preservando a unidade de tempo da bula. A busca usa nome, ingrediente ativo ou alvo biológico, com filtro opcional de cultura. As fontes estão no [README](../README.md#catálogo-de-referência).

## Banco de dados

O banco tem nove tabelas. Tudo pendura na fazenda: fazenda tem talhões e estoque, e talhão tem aplicações e ocorrências. `regras_bula` é a fonte da verdade para dose máxima e carência, e `auditoria` registra toda escrita, seja pelo formulário ou por uma tool.

A primeira migração cria as tabelas, a função e os triggers abaixo. A migração `0002_multiculturas` adiciona `talhoes.cultura`, as referências de `regras_bula` e `aplicacoes.planejada` e `aplicacoes.executada_em`. Talhões existentes são tratados como café, conforme o domínio inicial. Os registros históricos aprovados e pendentes passam a guardar como execução a data de aplicação já registrada, com `planejada = false` e saldo preservado.

A migração `0003_interesses` cria `interesses` com `id`, `nome`, `whatsapp`, `agronomo_id` (FK para `usuarios`), `status`, `criado_em` e `contatado_em`. O estado `novo` tem data de contato vazia e `contatado` exige uma data. Um índice único parcial em `(agronomo_id, whatsapp)` deduplica pedidos no estado `novo`. Nome e telefone ficam somente no registro, e a auditoria guarda o identificador, o responsável e o estado.

A migração `0004_localizacao_interesses` acrescenta `municipio` e `uf`. Os dois campos são obrigatórios nos novos pedidos e ficam vazios juntos nos pedidos já cadastrados. A localização aparece na fila privada do responsável e fica fora da auditoria.

### Tipos e tabelas

```sql
CREATE TYPE papel_usuario    AS ENUM ('produtor', 'agronomo');
CREATE TYPE status_aplicacao AS ENUM ('aprovada', 'pendente', 'recusada');
CREATE TYPE origem_registro  AS ENUM ('manual', 'agente');

CREATE TABLE usuarios (
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  nome        text NOT NULL,
  email       text NOT NULL UNIQUE,
  senha_hash  text NOT NULL,
  papel       papel_usuario NOT NULL,
  cadastrado_por uuid REFERENCES usuarios(id),
  ativo       boolean NOT NULL DEFAULT true,
  criado_em   timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE fazendas (
  id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  nome         text NOT NULL,
  municipio    text NOT NULL,
  uf           char(2) NOT NULL,
  produtor_id  uuid NOT NULL REFERENCES usuarios(id),
  agronomo_id  uuid REFERENCES usuarios(id),
  criado_em    timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE talhoes (
  id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  fazenda_id   uuid NOT NULL REFERENCES fazendas(id),
  nome         text NOT NULL,
  area_ha      numeric(8,2) NOT NULL CHECK (area_ha > 0),
  variedade    text,
  ano_plantio  int,
  UNIQUE (fazenda_id, nome)
);

CREATE TABLE produtos (
  id                 uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  nome_comercial     text NOT NULL,
  ingrediente_ativo  text NOT NULL,
  registro_mapa      text UNIQUE,
  fabricante         text,
  unidade            text NOT NULL CHECK (unidade IN ('L', 'kg')),
  exemplo            boolean NOT NULL DEFAULT false  -- true nos produtos do seed
);

CREATE TABLE regras_bula (
  id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  produto_id      uuid NOT NULL REFERENCES produtos(id),
  cultura         text NOT NULL,
  praga           text NOT NULL,
  dose_max_ha     numeric(10,3) NOT NULL CHECK (dose_max_ha > 0),  -- na unidade do produto, por hectare
  max_aplicacoes  int,
  carencia_dias   int NOT NULL CHECK (carencia_dias >= 0),
  pagina_bula     int,
  revisada        boolean NOT NULL DEFAULT false,
  revisada_por    uuid REFERENCES usuarios(id),
  UNIQUE (produto_id, cultura, praga)
);

CREATE TABLE estoque (
  fazenda_id  uuid NOT NULL REFERENCES fazendas(id),
  produto_id  uuid NOT NULL REFERENCES produtos(id),
  quantidade  numeric(12,3) NOT NULL DEFAULT 0 CHECK (quantidade >= 0),
  PRIMARY KEY (fazenda_id, produto_id)
);

CREATE TABLE aplicacoes (
  id                 uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  talhao_id          uuid NOT NULL REFERENCES talhoes(id),
  produto_id         uuid NOT NULL REFERENCES produtos(id),
  praga_alvo         text,
  dose_ha            numeric(10,3) NOT NULL CHECK (dose_ha > 0),
  data_aplicacao     date NOT NULL,
  status             status_aplicacao NOT NULL,
  origem             origem_registro NOT NULL,
  motivos_pendencia  text[] NOT NULL DEFAULT '{}',
  motivo_recusa      text,
  observacao         text,
  criado_por         uuid NOT NULL REFERENCES usuarios(id),
  revisado_por       uuid REFERENCES usuarios(id),
  revisado_em        timestamptz,
  criado_em          timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX aplicacoes_talhao_data ON aplicacoes (talhao_id, data_aplicacao DESC);
CREATE INDEX aplicacoes_pendentes   ON aplicacoes (status) WHERE status = 'pendente';

CREATE TABLE ocorrencias (
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  talhao_id     uuid NOT NULL REFERENCES talhoes(id),
  praga         text NOT NULL,
  severidade    text NOT NULL CHECK (severidade IN ('baixa', 'media', 'alta')),
  observada_em  date NOT NULL,
  observacao    text,
  origem        origem_registro NOT NULL,
  criado_por    uuid NOT NULL REFERENCES usuarios(id),
  criado_em     timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE auditoria (
  id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  usuario_id   uuid REFERENCES usuarios(id),
  origem       origem_registro NOT NULL,
  ferramenta   text,           -- nome da tool MCP quando origem = 'agente'
  acao         text NOT NULL,  -- ex.: 'aplicacao.criar', 'aplicacao.aprovar'
  entidade     text NOT NULL,
  entidade_id  text,
  antes        jsonb,
  depois       jsonb,
  criado_em    timestamptz NOT NULL DEFAULT now()
);
```

### Aviso de mudança para o front

Toda inserção ou alteração em `aplicacoes` e `ocorrencias` dispara um `NOTIFY` no canal `talhao_eventos`, com a fazenda no payload. A API escuta esse canal e repassa por SSE só para quem tem acesso àquela fazenda.

```sql
CREATE FUNCTION notificar_evento_talhao() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
  PERFORM pg_notify('talhao_eventos', json_build_object(
    'tabela', TG_TABLE_NAME,
    'acao', TG_OP,
    'id', NEW.id,
    'fazenda_id', (SELECT fazenda_id FROM talhoes WHERE id = NEW.talhao_id)
  )::text);
  RETURN NEW;
END $$;

CREATE TRIGGER aplicacoes_notificar AFTER INSERT OR UPDATE ON aplicacoes
  FOR EACH ROW EXECUTE FUNCTION notificar_evento_talhao();
CREATE TRIGGER ocorrencias_notificar AFTER INSERT OR UPDATE ON ocorrencias
  FOR EACH ROW EXECUTE FUNCTION notificar_evento_talhao();
```

O estoque muda junto com a confirmação de execução, na revisão de um registro histórico pendente, numa entrada manual ou numa correção de saldo. Ajustes aceitam zero e até três casas decimais. A exclusão remove o saldo de um produto na fazenda e preserva o catálogo e o histórico de aplicações. Ajuste e exclusão usam o mesmo bloqueio por fazenda dos débitos e são auditados na transação. Reaplicar o seed respeita exclusões explícitas. O front recarrega o estoque quando recebe um evento de aplicação ou corrige um saldo.

## API

O login grava um JWT num cookie httpOnly. Rotas privadas conferem a sessão e aplicam as permissões do recurso e do perfil. Quem tenta acessar uma fazenda de outra pessoa recebe 404.

### Login

- **Senha:** hash Argon2 com `pwdlib[argon2]`.
- **Token:** JWT com `PyJWT`, algoritmo HS256, claims `sub` (id do usuário), `papel` e `exp`. Validade em `JWT_EXPIRA_HORAS`; a v1 não tem refresh token, e o front volta para o login quando o token expira.
- **Cookie:** `talhao_token`, httpOnly, `SameSite=Lax`, `Secure` conforme `COOKIE_SECURE`. O cookie é necessário por causa do SSE: o `EventSource` do navegador não envia o cabeçalho `Authorization`, mas envia cookies com `withCredentials`.
- **CORS:** `allow_origins` vem de `CORS_ORIGENS` e `allow_credentials=True`. Em dev, `localhost:3000` e `localhost:8000` contam como o mesmo site, então o cookie Lax funciona.
- **Testes:** a dependência também aceita `Authorization: Bearer`, o que facilita o pytest e chamadas pelo terminal.

```python
# talhao_core/seguranca.py
from datetime import datetime, timedelta, timezone
import jwt
from pwdlib import PasswordHash
from .config import settings

hasher = PasswordHash.recommended()

def gerar_hash(senha: str) -> str:
    return hasher.hash(senha)

def conferir_senha(senha: str, senha_hash: str) -> bool:
    return hasher.verify(senha, senha_hash)

def criar_token(usuario_id: str, papel: str) -> str:
    expira = datetime.now(timezone.utc) + timedelta(hours=settings.jwt_expira_horas)
    dados = {"sub": usuario_id, "papel": papel, "exp": expira}
    return jwt.encode(dados, settings.jwt_secret, algorithm="HS256")

def ler_token(token: str) -> dict:
    return jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
```

```python
# talhao_api/deps.py
from typing import Annotated
from fastapi import Cookie, Depends, Header, HTTPException
from jwt import InvalidTokenError

def usuario_atual(
    talhao_token: Annotated[str | None, Cookie()] = None,
    authorization: Annotated[str | None, Header()] = None,
    db: Sessao = Depends(sessao),
) -> Usuario:
    token = talhao_token or (authorization or "").removeprefix("Bearer ").strip()
    if not token:
        raise HTTPException(401, "Faça login para continuar.")
    try:
        dados = ler_token(token)
    except InvalidTokenError:
        raise HTTPException(401, "Sessão expirada. Faça login de novo.")
    usuario = db.get(Usuario, dados["sub"])
    if usuario is None or not usuario.ativo:
        raise HTTPException(401, "Usuário inativo.")
    return usuario

def exigir_papel(papel: str):
    def checar(usuario: Usuario = Depends(usuario_atual)) -> Usuario:
        if usuario.papel != papel:
            raise HTTPException(403, f"Ação permitida só para {papel}.")
        return usuario
    return checar
```

```python
# talhao_api/rotas/auth.py
@router.post("/auth/login", response_model=UsuarioSaida)
def login(dados: LoginEntrada, resposta: Response, db: Sessao = Depends(sessao)):
    usuario = servicos.usuarios.autenticar(db, dados.email, dados.senha)
    if usuario is None:
        raise HTTPException(401, "E-mail ou senha incorretos.")
    token = criar_token(str(usuario.id), usuario.papel)
    resposta.set_cookie(
        "talhao_token", token, httponly=True, samesite="lax",
        secure=settings.cookie_secure, max_age=settings.jwt_expira_horas * 3600,
    )
    return usuario
```

### Rotas

"Com acesso" quer dizer: o produtor dono da fazenda ou o agrônomo responsável por ela. A checagem fica em `servicos.acesso`, nunca na rota.

| Método | Rota | Quem pode | O que faz | Fase |
| --- | --- | --- | --- | --- |
| POST | `/auth/login` | todos | confere e-mail e senha e grava o cookie | 1 |
| POST | `/auth/logout` | todos | apaga o cookie, inclusive se a sessão expirou | 1 |
| GET | `/auth/me` | logado | devolve o usuário atual | 1 |
| POST | `/interesses` | todos | recebe nome, WhatsApp com DDD, município e UF. Retorna 202 para pedido novo ou equivalente e 503 se a captação estiver indisponível | 1 |
| GET | `/interesses` | agrônomo | lista os próprios pedidos, com os novos primeiro e ordem decrescente de criação | 1 |
| POST | `/interesses/{id}/contatar` | agrônomo atribuído | grava o contato uma vez e preserva a data nos reenvios | 1 |
| GET | `/usuarios` | agrônomo | lista os produtores que cadastrou ou que atende em alguma fazenda | 1 |
| POST | `/usuarios` | agrônomo | cadastra um produtor | 1 |
| GET | `/fazendas` | logado | produtor: as dele; agrônomo: as que atende | 1 |
| POST | `/fazendas` | agrônomo | cria uma fazenda sob sua responsabilidade para um produtor que pode consultar | 1 |
| GET | `/fazendas/{id}/talhoes` | com acesso | lista os talhões | 1 |
| POST | `/fazendas/{id}/talhoes` | com acesso | cria um talhão | 1 |
| GET | `/produtos?busca=&cultura=` | logado | busca por nome, ingrediente ativo ou alvo, com filtro opcional de cultura | 1 |
| GET | `/produtos/{id}/regras` | logado | regras da bula do produto | 1 |
| GET | `/fazendas/{id}/estoque` | com acesso | saldo por produto | 1 |
| POST | `/fazendas/{id}/estoque/entradas` | com acesso | soma uma quantidade ao estoque | 1 |
| PATCH | `/fazendas/{id}/estoque/{produto_id}` | com acesso | atualiza a quantidade do saldo existente | 1 |
| DELETE | `/fazendas/{id}/estoque/{produto_id}` | com acesso | retira o saldo do produto da fazenda | 1 |
| POST | `/aplicacoes/validar` | com acesso ao talhão | confere sem gravar e devolve os motivos | 1 |
| POST | `/aplicacoes` | com acesso ao talhão | grava um planejamento pendente para hoje ou uma data futura | 1 |
| GET | `/fazendas/{id}/aplicacoes?status=` | com acesso | lista as aplicações | 1 |
| POST | `/aplicacoes/{id}/aprovar` | agrônomo da fazenda | autoriza o plano, com `conferiu_bula: true` para produtos reais | 1 |
| POST | `/aplicacoes/{id}/confirmar-execucao` | com acesso ao talhão | confirma a data efetiva e debita o estoque | 1 |
| POST | `/aplicacoes/{id}/recusar` | agrônomo da fazenda | recusa com um motivo | 1 |
| GET, POST | `/fazendas/{id}/ocorrencias` | com acesso | lista e registra ocorrências | 1 |
| GET | `/dashboard/carencia?fazenda_id=` | com acesso | situação da carência por talhão e data quando determinada | 1 |
| GET | `/dashboard/resumo` | logado | pendências, estoque baixo, aplicações por origem no mês | 1 |
| GET | `/eventos` | logado | stream SSE das fazendas que o usuário vê | 1 |
| GET | `/health` | todos | responde se a API e o banco estão de pé | 1 |
| POST | `/chat` | logado | envia uma mensagem ao orquestrador ADK | 2 |
| PATCH | `/regras/{id}` | agrônomo | corrige uma regra extraída e marca como revisada | 2 |

`AGRONOMO_INTERESSES_EMAIL` identifica a conta ativa de agrônomo que recebe novos pedidos. Uma troca de e-mail na configuração só afeta os envios posteriores. A fila só expõe pedidos ao agrônomo atribuído. As rotas privadas de interesse exigem login, devolvem 403 ao produtor e 404 se outro agrônomo tentar marcar o contato. A resposta das rotas privadas com dados do pedido tem `Cache-Control: no-store`. Veja a [spec de interesses](superpowers/specs/2026-12-14-safra-clara-interesses-design.md).

### Exemplo: registrar uma aplicação

Os valores abaixo são fictícios.

```json
POST /aplicacoes
{
  "talhao_id": "7d1e…",
  "produto_id": "c4a2…",
  "praga_alvo": "ferrugem",
  "dose_ha": 0.8,
  "data_aplicacao": "2026-12-08"
}

201 Created
{
  "id": "91fb…",
  "status": "pendente",
  "origem": "manual",
  "motivos_pendencia": ["dose acima da bula: 0,8 L/ha para um máximo de 0,6 L/ha"]
}
```

### Erros

| Código | Quando |
| --- | --- |
| 401 | sem cookie, token inválido ou expirado, usuário inativo |
| 403 | papel errado para a ação, para recursos aos quais a sessão tem acesso |
| 404 | recurso não existe ou o usuário não tem acesso à fazenda |
| 409 | plano vencido, saldo insuficiente ou ação incompatível com o estado do registro |
| 422 | entrada inválida, como dose negativa, planejamento no passado ou execução fora da janela autorizada |

### Eventos em tempo real

`talhao_api/eventos.py` abre uma conexão assíncrona do psycopg com `LISTEN talhao_eventos` quando a API sobe e repassa cada aviso para as conexões SSE abertas. Cada conexão guarda os ids das fazendas que o usuário vê e só recebe eventos delas. A resposta usa `EventSourceResponse` do `sse-starlette`, com um ping a cada 15 segundos para manter a conexão viva.

## Camada de serviço e regras

As regras de negócio moram só em `talhao_core.servicos`. A rota REST e a tool MCP montam um `Contexto` com quem está agindo e por qual caminho, e chamam a mesma função. Cada mutação roda numa transação e grava a linha de `auditoria` nela. O `NOTIFY` sai quando a transação confirma. Leituras e prévias são operações sem escrita. O cadastro de produtor registra o agrônomo em `cadastrado_por`, para permitir que ele crie a primeira fazenda. Um produtor também aparece para o agrônomo responsável por qualquer uma de suas fazendas.

```python
# talhao_core/servicos/aplicacoes.py
@dataclass(frozen=True)
class Contexto:
    usuario_id: UUID
    origem: Literal["manual", "agente"]
    ferramenta: str | None = None   # nome da tool quando origem = "agente"

def validar(db: Sessao, ctx: Contexto, dados: AplicacaoEntrada) -> Validacao: ...
def registrar(db: Sessao, ctx: Contexto, dados: AplicacaoEntrada) -> Aplicacao: ...
def aprovar(db: Sessao, ctx: Contexto, aplicacao_id: UUID, conferiu_bula: bool = False) -> Aplicacao: ...
def recusar(db: Sessao, ctx: Contexto, aplicacao_id: UUID, motivo: str) -> Aplicacao: ...
def confirmar_execucao(db: Sessao, ctx: Contexto, aplicacao_id: UUID, executada_em: date) -> Aplicacao: ...
```

### Validação de uma aplicação

O produtor informa `data_aplicacao` como data prevista, hoje ou no futuro. A prévia devolve os pontos de conferência. Todo novo plano entra como pendente, inclusive quando a prévia não tem apontamentos.

1. **Alvo informado:** sem `praga_alvo`, a prévia pede o alvo da aplicação.
2. **Cultura e alvo:** a consulta usa o produto, a cultura cadastrada no talhão e o nome comum ou científico do alvo.
3. **Regra revisada:** a regra usada precisa ter `revisada = true`. Senão, o motivo é "regra da bula ainda não revisada pelo agrônomo".
4. **Dose:** `dose_ha` não pode passar de `dose_max_ha` da regra.
5. **Número de aplicações:** regras de demonstração com `max_aplicacoes` contam execuções confirmadas nas janelas de 365 dias que contêm a data prevista. Limites de bulas por safra ou ciclo ficam em `limite_bula` para conferência do agrônomo.
6. **Estoque:** a quantidade usada, `dose_ha × area_ha`, não pode passar do saldo do produto na fazenda. O débito é arredondado para cima na resolução do estoque (0,001 L ou kg), preservando o consumo positivo.

A decisão de um plano novo não debita estoque. Para produto real, exige uma referência correspondente ao produto, à cultura e ao alvo, dose proposta até o máximo cadastrado e confirmação pelo agrônomo de que conferiu a bula completa e o receituário. Plano com data prevista vencida precisa de um novo envio. Após autorização, `POST /aplicacoes/{id}/confirmar-execucao` recebe `executada_em`, a partir da data prevista e da data da aprovação, até hoje. A confirmação revalida o saldo e grava execução, estoque e auditoria juntos, com bloqueio por fazenda para evitar duplo débito. A revisão de registros históricos mantém a baixa de estoque do fluxo antigo. Recusas exigem motivo e preservam o saldo.

### Carência

O formulário, a validação de datas, as ocorrências e os painéis usam a data civil de `America/Sao_Paulo`.

Para cada talhão, a data de fim da carência é a maior entre `executada_em + carencia_dias` das aplicações realizadas com regra revisada ou conferida para o plano pelo agrônomo. Planos aguardando revisão, autorizados sem execução e registros recusados ficam fora do cálculo. Registros históricos sem regra confiável deixam a carência indeterminada. Sem execução relevante, o painel mostra **Sem aplicações para calcular carência**.

### Testes mínimos da camada

- [ ] produtor A não enxerga fazenda nem talhão de B (404)
- [ ] dose acima da regra vira pendente com o motivo certo
- [ ] praga fora da bula vira pendente
- [ ] plano fica pendente, exige aprovação e baixa estoque uma única vez na confirmação da execução
- [ ] aprovar uma pendente sem saldo responde 409 e não muda nada
- [ ] aplicação em 1 de dezembro com carência de 15 dias libera o talhão em 16 de dezembro
- [ ] toda escrita gera uma linha em `auditoria` com a origem certa

## Servidor MCP e agentes

Os agentes escrevem no banco só pelas tools do servidor MCP, e cada tool chama a mesma camada de serviço do formulário. O usuário e a fazenda nunca vêm do modelo: um callback do ADK sobrescreve esses dois argumentos com o que está na sessão de quem fez login.

### Servidor MCP (fase 2)

- **Framework:** `FastMCP` do SDK oficial de MCP em Python, transporte Streamable HTTP na porta 8001, caminho `/mcp`.
- **Quem chama:** só o serviço de agentes, pela rede interna do Docker. Um middleware confere o cabeçalho `X-Servico-Token` contra `MCP_TOKEN_SERVICO`.
- **Identidade:** toda tool recebe `usuario_id` e `fazenda_id`, confere o acesso em `servicos.acesso` e monta `Contexto(origem="agente", ferramenta=<nome da tool>)`.

| Tool | O que o modelo informa | Devolve |
| --- | --- | --- |
| `listar_talhoes` | nada | id, nome, área e variedade de cada talhão |
| `buscar_produto` | nome ou ingrediente ativo | produtos encontrados com id e unidade |
| `consultar_estoque` | produto, opcional | saldo por produto |
| `validar_aplicacao` | talhão, produto, praga, dose por hectare, data | se passa e os motivos |
| `registrar_aplicacao` | os mesmos campos | id, status e motivos |
| `registrar_ocorrencia` | talhão, praga, severidade, data, observação | id |
| `resumo_carencia` | nada | por talhão, a data em que libera a colheita |
| `aprovar_aplicacao` | aplicação, decisão e motivo | novo status; só para agrônomo |

```python
# talhao_mcp/servidor.py
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("talhao")

@mcp.tool()
def registrar_aplicacao(
    usuario_id: str, fazenda_id: str,          # preenchidos pelo sistema
    talhao_id: str, produto_id: str, praga_alvo: str,
    dose_ha: float, data_aplicacao: str,
) -> dict:
    """Envia um planejamento de aplicação no talhão para revisão."""
    with sessao() as db:
        ctx = contexto_agente(db, usuario_id, fazenda_id, "registrar_aplicacao")
        ap = servicos.aplicacoes.registrar(db, ctx, AplicacaoEntrada(
            talhao_id=talhao_id, produto_id=produto_id, praga_alvo=praga_alvo,
            dose_ha=dose_ha, data_aplicacao=data_aplicacao,
        ))
        return {"id": str(ap.id), "status": ap.status, "motivos": ap.motivos_pendencia}

# sobe com uvicorn a partir de mcp.streamable_http_app(), com o middleware do token
```

### Agentes ADK (fase 2)

Os agentes rodam dentro da API: a rota `POST /chat` recebe `fazenda_id`, `mensagem` e `sessao_id`, confere o acesso e guarda `usuario_id`, `fazenda_id` e `papel` no estado da sessão antes de chamar o `Runner`. Na v1 a sessão fica em memória (`InMemorySessionService`).

| Agente | Papel | Ferramentas |
| --- | --- | --- |
| orquestrador | entende o pedido e transfere para o agente certo | sub-agentes `registro`, `bulas` e, na fase 3, `clima` |
| registro | registra e consulta aplicações, estoque, ocorrências e carência | `McpToolset` apontando para o servidor MCP |
| bulas | responde dúvidas de uso, EPI, preparo da calda e precauções, citando bula e página | função `buscar_bulas`, que chama o RAG |

```python
# talhao_agentes/callbacks.py
# Os nomes dos parâmetros precisam ser exatamente tool, args e tool_context.
def injetar_identidade(tool, args, tool_context):
    args["usuario_id"] = tool_context.state["usuario_id"]
    args["fazenda_id"] = tool_context.state["fazenda_id"]
    return None  # None = executa a tool com os args alterados
```

```python
# talhao_agentes/registro.py
from google.adk.agents import LlmAgent
from google.adk.tools.mcp_tool import McpToolset, StreamableHTTPConnectionParams

registro = LlmAgent(
    name="registro",
    model=settings.gemini_modelo,
    description="Registra e consulta aplicações, estoque, ocorrências e carência da fazenda.",
    instruction=(
        "Use listar_talhoes e buscar_produto para achar os ids. "
        "Antes de registrar, confirme com o produtor talhão, produto, praga, dose e data. "
        "Se o status vier pendente, explique os motivos e diga que o agrônomo vai revisar. "
        "Nunca sugira dose."
    ),
    tools=[McpToolset(connection_params=StreamableHTTPConnectionParams(
        url=settings.mcp_url,
        headers={"X-Servico-Token": settings.mcp_token_servico},
    ))],
    before_tool_callback=injetar_identidade,
)
```

```python
# talhao_agentes/orquestrador.py
orquestrador = LlmAgent(
    name="orquestrador",
    model=settings.gemini_modelo,
    instruction=(
        "Você atende produtores de café. Registros e consultas da fazenda vão para registro. "
        "Dúvidas sobre bulas vão para bulas. Responda em português, curto."
    ),
    sub_agents=[registro, bulas],
)
```

### Agente de clima via A2A (fase 3)

- **O que faz:** responde se dá para pulverizar numa janela de horas, a partir da previsão horária do Open-Meteo: temperatura, umidade, vento e probabilidade de chuva.
- **Como é feito:** um grafo em LangGraph com uma tool `previsao(lat, lon)`, exposto como servidor A2A com o `a2a-sdk`, com um AgentCard que descreve a skill de janela de pulverização.
- **Como o orquestrador chama:** `RemoteA2aAgent` apontando para o AgentCard em `CLIMA_A2A_URL`, adicionado à lista de sub-agentes.
- **Dado novo:** a fase 3 acrescenta `latitude` e `longitude` em `fazendas`.
- **Limites:** vento, temperatura, umidade e horas sem chuva ficam em configuração. Os valores iniciais precisam ser definidos com o agrônomo antes de entrar em uso.

## Ingestão e RAG das bulas

Um comando, `make ingest`, lê os PDFs de `dados/bulas` e gera duas saídas: linhas em `regras_bula` esperando revisão do agrônomo, e um índice de busca com FAISS e BM25. O RAG da v1 não usa LangChain: são `faiss-cpu`, `rank-bm25` e `sentence-transformers`, com a fusão escrita à mão.

Os PDFs vêm da consulta oficial do AGROFIT ou do site dos fabricantes. A Embrapa também oferece uma [API Agrofit](https://www.agroapi.cnptia.embrapa.br/portal/assets/docs/agrofit.pdf) com os produtos registrados, útil para conferir nome e registro.

### Passo a passo da ingestão

1. **Texto:** extrai o texto de cada página com PyMuPDF, guardando arquivo e número da página.
2. **Regras:** nas páginas com a tabela de uso, pede ao Gemini uma saída estruturada com produto, cultura, praga, dose máxima por hectare, número máximo de aplicações, carência e página. Entram as linhas das culturas atendidas pelo cadastro, sempre com `revisada = false`.
3. **Pedaços:** corta o texto em trechos de cerca de 800 caracteres, com 120 de sobreposição, sem partir uma tabela ao meio. Cada trecho leva produto, arquivo e página.
4. **Embeddings:** usa `intfloat/multilingual-e5-base` com vetores normalizados. Esse modelo espera o prefixo ` passage:  ` nos trechos e ` query:  ` na pergunta.
5. **FAISS:** grava um `IndexFlatIP` em `INDICE_DIR/bulas.faiss` e os trechos em `chunks.jsonl`. Com vetores normalizados, o produto interno é o cosseno, e alguns milhares de trechos dispensam índice aproximado.
6. **BM25:** é montado em memória quando a API sobe, a partir de `chunks.jsonl`, com texto em minúsculas e sem acento.

### Busca

`buscar_bulas(pergunta)` pega os 20 melhores do FAISS e os 20 melhores do BM25, junta as duas listas por Reciprocal Rank Fusion e devolve os 5 primeiros com texto, produto, arquivo e página. O BM25 garante que nome de produto e ingrediente ativo batam exatamente; o FAISS pega perguntas escritas de outro jeito.

```python
# talhao_rag/busca.py
def rrf(listas: list[list[int]], k: int = 60) -> list[int]:
    pontos: dict[int, float] = {}
    for lista in listas:
        for posicao, idx in enumerate(lista):
            pontos[idx] = pontos.get(idx, 0.0) + 1 / (k + posicao + 1)
    return sorted(pontos, key=pontos.get, reverse=True)
```

### Revisão e avaliação

- **Revisão (fase 2):** o agrônomo confere cada regra extraída contra a página da bula na tela de bulas e marca como revisada. Até lá, toda aplicação que usa essa regra fica pendente.
- **Avaliação (fase 3):** um arquivo `tests/rag/perguntas.jsonl` com 30 a 50 perguntas, a resposta esperada e a página de origem. A métrica principal é a fração de perguntas em que a página certa aparece entre os 5 trechos devolvidos.

## Front em Next.js

O front usa Next.js 16 com App Router, TypeScript e Tailwind, e fala direto com a API FastAPI mandando o cookie em toda chamada. Cada perfil tem sua área de rotas, e as listas se atualizam sozinhas quando chega um evento por SSE.

### Telas

| Rota | Perfil | O que mostra | Fase |
| --- | --- | --- | --- |
| `/` | público | apresentação, formulário em `#interesse` antes de “Para quem é” e link para o login | 1 |
| `/login` | todos | e-mail, senha e retorno à página pública | 1 |
| `/produtor` | produtor | seleção de fazenda, atalho para planejar aplicação, cadastro de talhão, carência, pendências e estoque baixo | 1 |
| `/produtor/aplicacoes` | produtor | planejamento, consulta de referências por cultura, histórico com registros recolhíveis e confirmação da execução | 1 |
| `/produtor/estoque` | produtor | saldo por produto, entradas, ajuste de quantidade e exclusão de saldo | 1 |
| `/produtor/ocorrencias` | produtor | lista e registro de ocorrências | 1 |
| `/produtor/chat` | produtor | conversa com o agente sobre a fazenda escolhida | 2 |
| `/agronomo` | agrônomo | carência por talhão, pendências por fazenda, aplicações por origem no mês e contagem de novos interesses | 1 |
| `/agronomo/aprovacoes` | agrônomo | fila de pendências com os motivos, para aprovar ou recusar | 1 |
| `/agronomo/interesses` | agrônomo | pedidos atribuídos com município e UF, link de WhatsApp e registro manual do contato | 1 |
| `/agronomo/fazendas/[id]` | agrônomo | tudo de uma fazenda numa tela | 1 |
| `/agronomo/produtores` | agrônomo | cadastro de produtores e fazendas | 1 |
| `/agronomo/bulas` | agrônomo | revisão das regras extraídas, ao lado da página da bula | 2 |

### Login e acesso

- **`lib/api.ts`:** um `fetch` com `credentials: "include"` e base em `NEXT_PUBLIC_API_URL`. Uma resposta 401 leva para `/login`.
- **`proxy.ts`:** no Next.js 16 o antigo `middleware.ts` virou `proxy.ts`, com a função exportada `proxy`. Ele só confere se o cookie `talhao_token` existe e redireciona para `/login` se não existir. A validação de verdade é o `/auth/me`.
- **Cookie entre portas:** cookie não separa por porta, então o cookie gravado pela API em `localhost:8000` chega ao `proxy.ts` em `localhost:3000`. Em produção, com subdomínios diferentes para front e API, o cookie precisa de `Domain` no domínio comum.
- **Layout por perfil:** `app/produtor/layout.tsx` e `app/agronomo/layout.tsx` chamam `/auth/me` e mandam para a área certa quem estiver no perfil errado.

### Dados e tempo real

- **Cache:** TanStack Query para buscar e guardar os dados, com chaves como `["aplicacoes", fazendaId]`.
- **`lib/eventos.ts`:** abre `new EventSource(API + "/eventos", { withCredentials: true })`. A cada evento, invalida as chaves de aplicações, estoque e dashboard daquela fazenda, e as telas recarregam sozinhas.
- **Formulário de aplicação:** enquanto o produtor preenche, o front chama `POST /aplicacoes/validar` e mostra os pontos de conferência. O plano sempre passa pelo agrônomo antes que a execução possa ser confirmada.
- **Origem visível:** cada aplicação mostra um selo "manual" ou "agente". É o que deixa claro, na demonstração, que o agente escreveu pelo MCP e a tela atualizou.

## Fases e critérios de pronto

São três fases, e cada uma só termina quando todos os itens dela funcionam numa máquina limpa. A fase 1 não tem IA nenhuma, e por isso a base fica testada antes de os agentes chegarem.

### Fase 1: base sem IA

- [ ] `make up`, `make migrate` e `make seed` sobem tudo do zero
- [ ] login funciona para produtor e agrônomo, com cookie httpOnly
- [ ] produtor cadastra talhão, entrada de estoque e aplicação pelo formulário
- [ ] o formulário mostra os motivos antes de salvar, e a execução confirmada após aprovação baixa o estoque
- [ ] agrônomo vê a fila de pendências e aprova ou recusa
- [ ] com duas abas abertas, a aplicação criada numa aparece na outra sem recarregar
- [ ] dashboard mostra a carência por talhão
- [ ] testes da camada de serviço passando

### Fase 2: agentes

- [ ] `make ingest` processa de 20 a 30 bulas de café
- [ ] agrônomo revisa as regras extraídas na tela de bulas
- [ ] `make agentes` sobe o servidor MCP com todas as tools
- [ ] no chat, "apliquei 0,5 L do produto X contra ferrugem no talhão 3 hoje" registra a aplicação com selo "agente", e a tela do agrônomo atualiza sozinha
- [ ] pedir no chat dados de outra fazenda não devolve nada
- [ ] o agente de bulas cita arquivo e página em toda resposta

### Fase 3: A2A e qualidade

- [ ] agente de clima em LangGraph responde via A2A
- [ ] o orquestrador manda "dá para pulverizar amanhã cedo?" para o agente de clima
- [ ] fazendas têm latitude e longitude
- [ ] conjunto de 30 a 50 perguntas e a taxa de acerto do RAG publicados no README
- [ ] README com GIF da demonstração e o diagrama da arquitetura

### Fica para a v2

- RLS por fazenda no Postgres
- documentos privados da fazenda no RAG: laudos de solo, receitas agronômicas e notas fiscais
- vetores saem do FAISS e vão para o pgvector
- sessões do ADK guardadas no banco em vez da memória
- refresh token no login
- deploy no Cloud Run, com Cloud SQL ou AlloyDB

## Como codar com o Claude Code

O Claude Code trabalha melhor com esta doc dentro do repositório e um `CLAUDE.md` na raiz com as regras do projeto. A partir daí, peça uma fase por vez, em passos pequenos, rodando os testes e fazendo commit ao fim de cada um.

### Preparação

1. Crie o repositório `talhao` e coloque o `CLAUDE.md` na raiz.
2. Exporte esta doc em Markdown e salve como `docs/arquitetura.md`.
3. Abra o Claude Code na pasta do repositório.

### Pedidos da fase 1, em ordem

1. "Leia o CLAUDE.md e o docs/arquitetura.md. Monte o esqueleto da fase 1: docker-compose, .env.example, Makefile, workspace do uv com os pacotes vazios e o app Next.js. Ainda sem regras de negócio."
2. "Crie os modelos SQLAlchemy e a primeira migração do Alembic com tipos, tabelas, função e triggers da seção Banco de dados. Depois escreva o scripts/seed.py com dados de exemplo."
3. "Implemente seguranca.py, deps.py e as rotas de auth com cookie httpOnly, com testes de login, logout e token expirado."
4. "Implemente servicos.acesso e servicos.aplicacoes com as seis checagens da seção Camada de serviço e os testes listados lá."
5. "Implemente as outras rotas da fase 1 e o /eventos com LISTEN/NOTIFY e SSE."
6. "Monte o front: login, proxy.ts, layouts por perfil, telas da fase 1 e lib/eventos.ts."

As fases 2 e 3 seguem o mesmo jeito: um pedido por peça da seção correspondente, sempre com os itens de "pronto" da fase como critério.
