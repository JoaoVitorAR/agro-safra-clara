from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from talhao_api.main import app
from talhao_core.db import sessao


def test_health_com_banco():
    assert TestClient(app).get("/health").json() == {"status": "ok"}


def test_health_sem_banco():
    class BancoIndisponivel:
        def execute(self, statement):
            raise OperationalError(str(statement), {}, OSError("indisponível"))

    app.dependency_overrides[sessao] = lambda: BancoIndisponivel()
    try:
        assert TestClient(app).get("/health").status_code == 503
    finally:
        app.dependency_overrides.pop(sessao)
