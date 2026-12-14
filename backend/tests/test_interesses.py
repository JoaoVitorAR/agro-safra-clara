from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from talhao_api.main import app
from talhao_core.config import settings
from talhao_core.modelos import Auditoria, Interesse, Usuario
from talhao_core.seguranca import criar_token


PEDIDO = {"nome": "Produtor de teste", "whatsapp": "(31) 90000-1234", "municipio": " Três Pontas ", "uf": "MG"}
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
        assert (pedido.municipio, pedido.uf) == ("Três Pontas", "MG")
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


@pytest.mark.parametrize("campo,valor", [
    ("nome", "  "), ("whatsapp", "(31) 123"), ("whatsapp", "+54 31 90000-1234"),
    ("municipio", "  "), ("uf", "XX"),
])
def test_envio_invalido(sistema, campo, valor):
    assert TestClient(app).post("/interesses", json={**PEDIDO, campo: valor}).status_code == 422


def autenticado(usuario_id, papel="agronomo"):
    token = criar_token(str(usuario_id), papel)
    return TestClient(app, headers={"Authorization": f"Bearer {token}"})


def test_localizacao_obrigatoria_para_novos_pedidos(sistema):
    incompleto = {"nome": PEDIDO["nome"], "whatsapp": PEDIDO["whatsapp"]}
    assert TestClient(app).post("/interesses", json=incompleto).status_code == 422


def test_pedido_antigo_sem_localizacao_continua_na_fila(sistema):
    fabrica, fazenda, _, _ = sistema
    with fabrica.begin() as db:
        db.add(Interesse(nome="Pedido anterior", whatsapp="5531900001234", agronomo_id=fazenda.agronomo_id))
    resposta = autenticado(fazenda.agronomo_id).get("/interesses")
    assert resposta.status_code == 200
    item, = resposta.json()
    assert item["municipio"] is None and item["uf"] is None


@pytest.fixture
def outro_agronomo(sistema):
    fabrica, _, _, _ = sistema
    with fabrica.begin() as db:
        usuario = Usuario(nome="Outro agrônomo", email="outro@talhao.test", senha_hash="inutilizado", papel="agronomo")
        db.add(usuario)
    return usuario.id


def test_isolamento_da_fila(sistema, outro_agronomo):
    _, fazenda, _, _ = sistema
    visitante = TestClient(app)
    assert visitante.post("/interesses", json=PEDIDO).status_code == 202
    assert visitante.get("/interesses").status_code == 401
    assert autenticado(fazenda.produtor_id, "produtor").get("/interesses").status_code == 403
    resposta = autenticado(fazenda.agronomo_id).get("/interesses")
    assert resposta.headers["cache-control"] == "no-store"
    item = resposta.json()[0]
    assert set(item) == {"id", "nome", "whatsapp", "municipio", "uf", "status", "criado_em", "contatado_em"}
    assert (item["municipio"], item["uf"]) == ("Três Pontas", "MG")
    outro = autenticado(outro_agronomo)
    assert outro.get("/interesses").json() == []
    assert outro.post(f'/interesses/{item["id"]}/contatar').status_code == 404


def test_marcar_contato_idempotente(sistema):
    fabrica, fazenda, _, _ = sistema
    visitante, agronomo = TestClient(app), autenticado(fazenda.agronomo_id)
    assert visitante.post("/interesses", json=PEDIDO).status_code == 202
    item = agronomo.get("/interesses").json()[0]
    rota = f'/interesses/{item["id"]}/contatar'
    primeira = agronomo.post(rota).json()
    assert primeira["status"] == "contatado" and primeira["contatado_em"]
    assert agronomo.post(rota).json() == primeira
    with fabrica() as db:
        auditado = db.scalars(select(Auditoria).where(Auditoria.acao == "interesse.contatar")).one()
        assert auditado.usuario_id == fazenda.agronomo_id
        assert auditado.depois == {"status": "contatado", "agronomo_id": str(fazenda.agronomo_id)}


def test_novo_interesse_depois_de_contatado(sistema):
    _, fazenda, _, _ = sistema
    anonimo, agronomo = TestClient(app), autenticado(fazenda.agronomo_id)
    assert anonimo.post("/interesses", json=PEDIDO).status_code == 202
    item = agronomo.get("/interesses").json()[0]
    assert agronomo.post(f'/interesses/{item["id"]}/contatar').status_code == 200
    assert anonimo.post("/interesses", json=PEDIDO).status_code == 202
    novo, antigo = agronomo.get("/interesses").json()
    assert (novo["status"], antigo["status"]) == ("novo", "contatado")
    assert antigo["id"] == item["id"] and novo["id"] != item["id"]


def test_troca_de_responsavel_preserva_atribuicao(sistema, outro_agronomo, monkeypatch):
    _, fazenda, _, _ = sistema
    anonimo, original = TestClient(app), autenticado(fazenda.agronomo_id)
    assert anonimo.post("/interesses", json=PEDIDO).status_code == 202
    primeiro = original.get("/interesses").json()
    monkeypatch.setattr(settings, "agronomo_interesses_email", "outro@talhao.test")
    assert anonimo.post("/interesses", json=PEDIDO).status_code == 202
    assert original.get("/interesses").json() == primeiro
    assert len(autenticado(outro_agronomo).get("/interesses").json()) == 1
