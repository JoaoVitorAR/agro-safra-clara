from alembic import op

revision = "0002_multiculturas"
down_revision = "0001_base"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        ALTER TABLE talhoes ADD COLUMN cultura text NOT NULL DEFAULT 'café';
        ALTER TABLE regras_bula
            ADD COLUMN fonte_url text,
            ADD COLUMN alvo_cientifico text,
            ADD COLUMN dose_bula text,
            ADD COLUMN limite_bula text;
        ALTER TABLE aplicacoes
            ADD COLUMN planejada boolean NOT NULL DEFAULT false,
            ADD COLUMN executada_em date;
        UPDATE aplicacoes SET executada_em = data_aplicacao WHERE status <> 'recusada';
    """)


def downgrade():
    op.execute("""
        ALTER TABLE aplicacoes DROP COLUMN executada_em, DROP COLUMN planejada;
        ALTER TABLE regras_bula DROP COLUMN limite_bula, DROP COLUMN dose_bula,
            DROP COLUMN alvo_cientifico, DROP COLUMN fonte_url;
        ALTER TABLE talhoes DROP COLUMN cultura;
    """)
