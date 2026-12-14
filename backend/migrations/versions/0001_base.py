from alembic import op

revision = "0001_base"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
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

    """)


def downgrade():
    op.execute("""
        DROP TABLE auditoria, ocorrencias, aplicacoes, estoque, regras_bula,
            produtos, talhoes, fazendas, usuarios;
        DROP FUNCTION notificar_evento_talhao();
        DROP TYPE origem_registro, status_aplicacao, papel_usuario;
    """)
