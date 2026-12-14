from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from talhao_api.main import app
from talhao_core.config import settings
from talhao_core.modelos import Auditoria, Interesse, Usuario


PEDIDO = {"nome": "Produtor de teste", "whatsapp": "(31) 90000-1234"}
RECIBO = {"mensagem": "Recebemos seu interesse."}


@pytest.fixture(autouse=True)
def responsavel(monkeypatch):
    monkeypatch.setattr(settings, "agronomo_interesses_email", "agronomo@talhao.test")


def test_envio_publico(sistema):
    fabrica, fazenda, _, _ = sistema
    resposta = TestClient(app).post("/interesses", json=PEDIDO)
    assert resposta.status_code == 202, resposta.text
    assert resposta.json() == RECIBO
    with fabrica() as db:
        pedido = db.scalars(select(Interesse)).one()
        assert (pedido.agronomo_id, pedido.whatsapp, pedido.status) == (fazenda.agronomo_id, "5531900001234", "novo")
        auditoria = db.scalars(select(Auditoria).where(Auditoria.acao == "interesse.registrar")).one()
        assert auditoria.usuario_id is None
        assert auditoria.depois == {"status": "novo", "agronomo_id": str(fazenda.agronomo_id)}


def test_envio_concorrente_idempotente(sistema):
    fabrica, _, _, _ = sistema
    barreira = Barrier(2, timeout=5)

    def enviar(telefone):
        barreira.wait()
        resposta = TestClient(app).post("/interesses", json={**PEDIDO, "whatsapp": telefone})
        assert resposta.json() == RECIBO
        return resposta.status_code

    with ThreadPoolExecutor(2) as pool:
        assert list(pool.map(enviar, [PEDIDO["whatsapp"], "+55 (31) 90000-1234"])) == [202, 202]
    with fabrica() as db:
        assert len(db.scalars(select(Interesse)).all()) == 1
        assert len(db.scalars(select(Auditoria).where(Auditoria.acao == "interesse.registrar")).all()) == 1


def test_responsavel_indisponivel(sistema, monkeypatch):
    fabrica, fazenda, _, _ = sistema
    cliente = TestClient(app)
    for email in ("", "produtor1@talhao.test"):
        monkeypatch.setattr(settings, "agronomo_interesses_email", email)
        assert cliente.post("/interesses", json=PEDIDO).status_code == 503
    with fabrica.begin() as db:
        db.get(Usuario, fazenda.agronomo_id).ativo = False
    monkeypatch.setattr(settings, "agronomo_interesses_email", "agronomo@talhao.test")
    assert cliente.post("/interesses", json=PEDIDO).status_code == 503
    with fabrica() as db:
        assert db.scalars(select(Interesse)).all() == []


@pytest.mark.parametrize("campo,valor", [("nome", "  "), ("whatsapp", "(31) 123"), ("whatsapp", "+54 31 90000-1234")])
def test_envio_invalido(sistema, campo, valor):
    assert TestClient(app).post("/interesses", json={**PEDIDO, campo: valor}).status_code == 422
