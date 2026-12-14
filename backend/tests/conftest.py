from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, make_url, select, text
from sqlalchemy.orm import sessionmaker

from talhao_api.main import app
from talhao_core.auditoria import Contexto
from talhao_core.config import settings
from talhao_core.db import sessao
from talhao_core.modelos import Fazenda, Produto, Talhao
from talhao_core.servicos.exemplos import criar_exemplos


@pytest.fixture
def sistema(monkeypatch):
    url = make_url(settings.test_database_url)
    assert url.database.endswith("_test")
    admin = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        if not conn.scalar(text("SELECT 1 FROM pg_database WHERE datname = :nome"), {"nome": url.database}):
            conn.exec_driver_sql(f'CREATE DATABASE "{url.database.replace(chr(34), chr(34) * 2)}"')
    admin.dispose()
    schema = "teste_" + uuid4().hex
    engine = create_engine(url, connect_args={"options": f"-c search_path={schema}"})
    with engine.begin() as conn:
        conn.exec_driver_sql(f"CREATE SCHEMA {schema}")
    fabrica = sessionmaker(engine, expire_on_commit=False)
    config = Config("alembic.ini")
    try:
        with engine.begin() as conn:
            config.attributes["connection"] = conn
            command.upgrade(config, "head")
        with fabrica() as db:
            for _ in range(2):
                criar_exemplos(db, Contexto(None, "manual"))
            assert len(db.scalars(select(Produto)).all()) == 13
            fazenda = db.scalar(select(Fazenda).where(Fazenda.nome == "Boa Vista"))
            talhao = db.scalar(select(Talhao).where(Talhao.fazenda_id == fazenda.id).order_by(Talhao.nome))
            produto = db.scalar(select(Produto).where(Produto.nome_comercial == "Produto fictício 01"))
            assert produto.exemplo

        def abrir():
            with fabrica() as db:
                yield db
        app.dependency_overrides[sessao] = abrir
        monkeypatch.setattr(settings, "jwt_secret", "segredo-exclusivo-dos-testes-locais-1234")
        yield fabrica, fazenda, talhao, produto
    finally:
        app.dependency_overrides.pop(sessao, None)
        with engine.begin() as conn:
            conn.exec_driver_sql(f"DROP SCHEMA {schema} CASCADE")
        engine.dispose()
