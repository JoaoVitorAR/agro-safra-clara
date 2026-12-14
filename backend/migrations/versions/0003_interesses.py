from alembic import op

revision = "0003_interesses"
down_revision = "0002_multiculturas"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        CREATE TABLE interesses (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            nome text NOT NULL,
            whatsapp text NOT NULL,
            agronomo_id uuid NOT NULL REFERENCES usuarios(id),
            status text NOT NULL DEFAULT 'novo' CHECK (status IN ('novo', 'contatado')),
            criado_em timestamptz NOT NULL DEFAULT now(),
            contatado_em timestamptz,
            CHECK ((status = 'contatado') = (contatado_em IS NOT NULL))
        );
        CREATE UNIQUE INDEX interesses_novos_por_telefone
            ON interesses (agronomo_id, whatsapp) WHERE status = 'novo';
    """)


def downgrade():
    op.execute("DROP TABLE interesses")
