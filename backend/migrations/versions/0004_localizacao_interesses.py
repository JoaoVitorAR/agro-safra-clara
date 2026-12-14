from alembic import op

revision = "0004_localizacao_interesses"
down_revision = "0003_interesses"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        ALTER TABLE interesses
            ADD COLUMN municipio varchar(120),
            ADD COLUMN uf varchar(2),
            ADD CONSTRAINT interesses_localizacao_completa
                CHECK ((municipio IS NULL) = (uf IS NULL));
    """)


def downgrade():
    op.execute("""
        ALTER TABLE interesses
            DROP CONSTRAINT interesses_localizacao_completa,
            DROP COLUMN uf,
            DROP COLUMN municipio;
    """)
