from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from threading import Barrier
from uuid import NAMESPACE_URL, uuid5

import json
import psycopg
from fastapi.testclient import TestClient
from sqlalchemy import make_url, select

from talhao_api.main import app
from talhao_core.auditoria import Contexto
from talhao_core.calendario import hoje
from talhao_core.config import settings
from talhao_core.modelos import Aplicacao, Auditoria, Estoque, Produto, Talhao, Usuario
from talhao_core.seguranca import criar_token
from talhao_core.servicos.exemplos import criar_exemplos


def entrar(email):
    cliente = TestClient(app)
    resposta = cliente.post("/auth/login", json={"email": email + "@talhao.test", "senha": "Talhao-demo-2026"})
    assert resposta.status_code == 200, resposta.text
    assert "httponly" in resposta.headers["set-cookie"].lower()
    assert "senha_hash" not in resposta.json()
    return cliente


def entrada(talhao, produto, dose="0.500", praga="ferrugem", dia=None):
    return {"talhao_id": str(talhao.id), "produto_id": str(produto.id), "dose_ha": dose,
            "praga_alvo": praga, "data_aplicacao": (dia or hoje()).isoformat()}


def test_planejar_aprovar_executar_e_isolar(sistema):
    fabrica, fazenda, talhao, produto = sistema
    produtor = entrar("produtor1")
    outro = entrar("produtor2")
    agronomo = entrar("agronomo")
    url = f"/fazendas/{fazenda.id}"
    assert outro.get(url + "/talhoes").status_code == 404
    assert outro.post("/aplicacoes", json=entrada(talhao, produto)).status_code == 404
    assert produtor.post("/aplicacoes/validar", json=entrada(talhao, produto)).json() == {
        "aprovada": True, "motivos_pendencia": [],
    }
    assert produtor.get(url + "/aplicacoes").json() == []
    registro = produtor.post("/aplicacoes", json=entrada(talhao, produto)).json()
    rota = f'/aplicacoes/{registro["id"]}'
    dados_execucao = {"executada_em": hoje().isoformat()}
    assert registro["status"] == "pendente"
    assert produtor.post(rota + "/confirmar-execucao", json=dados_execucao).status_code == 409
    assert produtor.post(rota + "/aprovar").status_code == 403
    assert outro.post(rota + "/confirmar-execucao", json=dados_execucao).status_code == 404
    assert agronomo.post(rota + "/aprovar").json()["status"] == "aprovada"
    assert produtor.get(url + "/estoque").json()[0]["quantidade"] == "20.000"
    carencia = f"/dashboard/carencia?fazenda_id={fazenda.id}"
    assert produtor.get(carencia).json()[0]["situacao"] == "sem_aplicacoes"
    assert produtor.post(rota + "/confirmar-execucao", json=dados_execucao).json()["executada_em"] == hoje().isoformat()
    assert produtor.get(carencia).json()[0]["situacao"] == "em_carencia"
    saldo = produtor.get(url + "/estoque").json()[0]
    assert saldo["quantidade"] == "19.000"
    with fabrica() as db:
        auditoria = db.scalar(select(Auditoria).where(Auditoria.acao == "aplicacao.executar"))
        assert auditoria.depois["debito"] == "1.000"
    assert produtor.post("/auth/logout").status_code == 204
    assert produtor.get("/auth/me").status_code == 401


def test_carencia_recusa_e_estoque(sistema):
    _, fazenda, talhao, produto = sistema
    produtor, agronomo = entrar("produtor1"), entrar("agronomo")
    consulta = f"/dashboard/carencia?fazenda_id={fazenda.id}"
    incorreta = entrada(talhao, produto, praga="alvo inexistente")
    previa = produtor.post("/aplicacoes/validar", json=incorreta).json()
    item = produtor.post("/aplicacoes", json=incorreta).json()
    assert item["motivos_pendencia"] == previa["motivos_pendencia"]
    assert item["status"] == "pendente"
    assert produtor.get(consulta).json()[0]["situacao"] == "sem_aplicacoes"
    assert agronomo.post(f'/aplicacoes/{item["id"]}/recusar', json={"motivo": "Lançamento incorreto"}).json()["motivo_recusa"] == "Lançamento incorreto"
    assert produtor.get(consulta).json()[0]["situacao"] == "sem_aplicacoes"
    pendente = produtor.post("/aplicacoes", json=entrada(talhao, produto, dose="21")).json()
    revisao = agronomo.post(f'/aplicacoes/{pendente["id"]}/aprovar')
    assert revisao.status_code == 409, revisao.text
    assert produtor.get(f"/fazendas/{fazenda.id}/estoque").json()[0]["quantidade"] == "20.000"
    assert agronomo.get("/dashboard/resumo").status_code == 200


def test_previa_conta_execucoes_historicas(sistema):
    fabrica, fazenda, talhao, produto = sistema
    produtor = entrar("produtor1")
    with fabrica.begin() as db:
        for dias in (0, 1, 2):
            dia = hoje() - timedelta(days=dias)
            db.add(Aplicacao(talhao_id=talhao.id, produto_id=produto.id, praga_alvo="ferrugem", dose_ha="0.5",
                            data_aplicacao=dia, executada_em=dia, status="aprovada", origem="manual",
                            criado_por=fazenda.produtor_id))
    resposta = produtor.post("/aplicacoes", json=entrada(talhao, produto, dia=hoje() + timedelta(days=1)))
    assert resposta.json()["status"] == "pendente"
    assert "365 dias" in resposta.json()["motivos_pendencia"][0]


def test_aprovacao_concorrente(sistema):
    _, fazenda, talhao, produto = sistema
    produtor = entrar("produtor1")
    item = produtor.post("/aplicacoes", json=entrada(talhao, produto, dose="0.8")).json()
    clientes = [entrar("agronomo"), entrar("agronomo")]
    barreira = Barrier(2, timeout=5)

    def aprovar(cliente):
        barreira.wait()
        return cliente.post(f'/aplicacoes/{item["id"]}/aprovar').status_code

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(aprovar, clientes)) == [200, 409]
    assert produtor.get(f"/fazendas/{fazenda.id}/estoque").json()[0]["quantidade"] == "20.000"


def test_produtor_sem_fazenda(sistema):
    fabrica, _, _, _ = sistema
    from talhao_core.seguranca import gerar_hash
    with fabrica.begin() as db:
        db.add(Usuario(nome="Outro agrônomo", email="outro@talhao.test",
                       papel="agronomo", senha_hash=gerar_hash("Talhao-demo-2026")))
    agronomo, outro = entrar("agronomo"), entrar("outro")
    novo = agronomo.post("/usuarios", json={"nome": "Novo", "email": "novo@talhao.test", "senha": "senha-local"}).json()
    assert novo["id"] in {item["id"] for item in agronomo.get("/usuarios").json()}
    dados = {"nome": "Nova", "municipio": "Varginha", "uf": "MG", "produtor_id": novo["id"]}
    assert outro.post("/fazendas", json=dados).status_code == 404
    assert agronomo.post("/fazendas", json=dados).status_code == 201


def test_evento_sai_so_apos_commit(sistema):
    fabrica, fazenda, talhao, produto = sistema
    produtor = entrar("produtor1")
    url = make_url(settings.test_database_url).set(drivername="postgresql")
    with psycopg.connect(url.render_as_string(hide_password=False), autocommit=True) as escuta:
        escuta.execute("LISTEN talhao_eventos")
        with fabrica() as db:
            db.add(Aplicacao(talhao_id=talhao.id, produto_id=produto.id, dose_ha="0.5",
                            data_aplicacao=date.today(), status="pendente", origem="manual",
                            criado_por=fazenda.produtor_id))
            db.flush()
            db.rollback()
        assert next(escuta.notifies(timeout=0.15), None) is None
        item = produtor.post("/aplicacoes", json=entrada(talhao, produto)).json()
        aviso = next(escuta.notifies(timeout=3, stop_after=1), None)
        assert aviso is not None
        assert json.loads(aviso.payload) == {
            "tabela": "aplicacoes", "acao": "INSERT", "id": item["id"], "fazenda_id": str(fazenda.id),
        }


def test_confirmacao_concorrente_debita_uma_vez(sistema):
    _, fazenda, talhao, produto = sistema
    clientes = [entrar("produtor1"), entrar("produtor1")]
    agronomo = entrar("agronomo")
    item = clientes[0].post("/aplicacoes", json=entrada(talhao, produto)).json()
    rota = f'/aplicacoes/{item["id"]}'
    assert agronomo.post(rota + "/aprovar").status_code == 200
    barreira = Barrier(2, timeout=5)

    def confirmar(cliente):
        barreira.wait()
        return cliente.post(rota + "/confirmar-execucao", json={"executada_em": hoje().isoformat()}).status_code

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(confirmar, clientes)) == [200, 409]
    assert clientes[0].get(f"/fazendas/{fazenda.id}/estoque").json()[0]["quantidade"] == "19.000"


def test_token_expirado(sistema, monkeypatch):
    _, fazenda, _, _ = sistema
    monkeypatch.setattr(settings, "jwt_expira_horas", -1)
    token = criar_token(str(fazenda.produtor_id), "produtor")
    assert TestClient(app).get("/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_talhao_estoque_e_ocorrencia(sistema):
    _, fazenda, _, produto = sistema
    produtor = entrar("produtor1")
    url = f"/fazendas/{fazenda.id}"
    talhao = produtor.post(url + "/talhoes", json={"nome": "Novo", "area_ha": "2.5"})
    assert talhao.status_code == 201, talhao.text
    entrada_estoque = produtor.post(url + "/estoque/entradas", json={
        "produto_id": str(produto.id), "quantidade": "0.25",
    })
    assert entrada_estoque.status_code == 201, entrada_estoque.text
    assert produtor.get(url + "/estoque").json()[0]["quantidade"] == "20.250"
    ocorrencia = produtor.post(url + "/ocorrencias", json={
        "talhao_id": talhao.json()["id"], "praga": "ferrugem",
        "severidade": "baixa", "observada_em": date.today().isoformat(),
    })
    assert ocorrencia.status_code == 201, ocorrencia.text
    assert produtor.get(url + "/ocorrencias").json()[0]["id"] == ocorrencia.json()["id"]


def test_consumo_positivo_com_saldo_zero(sistema):
    fabrica, fazenda, talhao, produto = sistema
    with fabrica.begin() as db:
        db.get(Talhao, talhao.id).area_ha = Decimal("0.01")
        db.get(Estoque, (fazenda.id, produto.id)).quantidade = Decimal("0")
    produtor = entrar("produtor1")
    registro = produtor.post("/aplicacoes", json=entrada(talhao, produto, dose="0.001")).json()
    assert registro["status"] == "pendente"
    assert "Estoque insuficiente." in registro["motivos_pendencia"]


def test_ajustar_e_excluir_saldo_preserva_historico(sistema):
    fabrica, fazenda, talhao, produto = sistema
    dono, outro = entrar("produtor1"), entrar("produtor2")
    base = f"/fazendas/{fazenda.id}"
    rota = f"{base}/estoque/{produto.id}"
    registro = dono.post("/aplicacoes", json=entrada(talhao, produto)).json()
    assert outro.patch(rota, json={"quantidade": "1"}).status_code == 404
    assert outro.delete(rota).status_code == 404
    for quantidade in ("-1", "0.0001", "1000000000"):
        assert dono.patch(rota, json={"quantidade": quantidade}).status_code == 422
    assert dono.patch(rota, json={"quantidade": "0"}).status_code == 204
    assert dono.get(base + "/estoque").json()[0]["quantidade"] == "0.000"
    assert dono.patch(rota, json={"quantidade": "5.125"}).status_code == 204
    assert dono.get(base + "/estoque").json()[0]["quantidade"] == "5.125"
    assert dono.delete(rota).status_code == 204
    assert dono.delete(rota).status_code == 404
    assert dono.patch(rota, json={"quantidade": "2"}).status_code == 404
    with fabrica() as db:
        criar_exemplos(db, Contexto(None, "manual"))
        eventos = db.scalars(select(Auditoria).where(
            Auditoria.entidade_id == f"{fazenda.id}/{produto.id}",
            Auditoria.acao.in_(("estoque.ajustar", "estoque.remover")),
        ).order_by(Auditoria.id)).all()
        assert [(e.acao, Decimal(e.antes["quantidade"])) for e in eventos] == [
            ("estoque.ajustar", Decimal("20")), ("estoque.ajustar", Decimal("0")),
            ("estoque.remover", Decimal("5.125")),
        ]
        assert all(e.usuario_id == fazenda.produtor_id for e in eventos)
    assert all(item["produto_id"] != str(produto.id) for item in dono.get(base + "/estoque").json())
    assert dono.get(base + "/aplicacoes").json()[0]["id"] == registro["id"]
    assert dono.post(base + "/estoque/entradas", json={"produto_id": str(produto.id), "quantidade": "2"}).status_code == 201
    assert dono.get(base + "/estoque").json()[0]["quantidade"] == "2.000"


def test_data_civil_da_fazenda():
    from talhao_core.calendario import hoje
    assert hoje(datetime(2026, 12, 15, 1, tzinfo=timezone.utc)) == date(2026, 12, 14)


def test_planejamento_aceita_futuro_e_rejeita_passado(sistema):
    _, _, talhao, produto = sistema
    produtor = entrar("produtor1")
    futuro = produtor.post("/aplicacoes", json=entrada(talhao, produto, dia=hoje() + timedelta(days=2)))
    assert futuro.status_code == 201, futuro.text
    assert futuro.json()["status"] == "pendente"
    assert futuro.json()["executada_em"] is None
    rota = f'/aplicacoes/{futuro.json()["id"]}'
    assert entrar("agronomo").post(rota + "/aprovar").status_code == 200
    assert produtor.post(rota + "/confirmar-execucao", json={"executada_em": hoje().isoformat()}).status_code == 422
    passado = produtor.post("/aplicacoes", json=entrada(talhao, produto, dia=hoje() - timedelta(days=1)))
    assert passado.status_code == 422


def test_seed_distribui_culturas_e_estoques(sistema):
    for conta, nome, produtos in (
        ("produtor1", "Boa Vista", {"Produto fictício 01": "café", "Produto fictício 10": "milho"}),
        ("produtor2", "Monte Verde", {"Produto fictício 06": "soja", "Produto fictício 07": "cana-de-açúcar"}),
    ):
        produtor = entrar(conta)
        fazenda, = produtor.get("/fazendas").json()
        assert fazenda["nome"] == nome
        url = f'/fazendas/{fazenda["id"]}'
        talhoes = produtor.get(url + "/talhoes").json()
        assert sorted(item["cultura"] for item in talhoes) == sorted(produtos.values())
        estoque = produtor.get(url + "/estoque").json()
        assert {item["nome_comercial"] for item in estoque} == produtos.keys()
        for item in estoque:
            regras = produtor.get(f'/produtos/{item["produto_id"]}/regras').json()
            assert any(regra["cultura"] == produtos[item["nome_comercial"]] for regra in regras)


def test_seed_ajusta_exemplos_antigos_e_preserva_dados_usados(sistema):
    fabrica, fazenda, _, _ = sistema
    with fabrica.begin() as db:
        antigos = {}
        for cultura in ("girassol", "soja", "algodão"):
            chave = uuid5(NAMESPACE_URL, f"talhao.exemplo/talhao/1/{cultura}")
            antigos[cultura] = str(chave)
            db.merge(Talhao(id=chave, fazenda_id=fazenda.id, nome=f"Talhão de {cultura}",
                            area_ha=Decimal("2"), cultura=cultura))
        produtos = {}
        for numero in (3, 4, 5):
            chave = uuid5(NAMESPACE_URL, f"talhao.exemplo/produto/{numero}")
            produtos[numero] = str(chave)
            db.merge(Produto(id=chave, nome_comercial=f"Produto fictício {numero:02}",
                             ingrediente_ativo=f"Ingrediente fictício {numero:02}", unidade="L", exemplo=True))
            db.merge(Estoque(fazenda_id=fazenda.id, produto_id=chave, quantidade=Decimal("20")))

    produtor = entrar("produtor1")
    url = f"/fazendas/{fazenda.id}"
    assert produtor.post(url + "/ocorrencias", json={
        "talhao_id": antigos["soja"], "praga": "crestamento-foliar", "severidade": "baixa",
        "observada_em": hoje().isoformat(),
    }).status_code == 201
    assert produtor.post("/aplicacoes", json={
        "talhao_id": antigos["algodão"], "produto_id": produtos[5], "dose_ha": "0.5",
        "data_aplicacao": hoje().isoformat(),
    }).status_code == 201
    assert produtor.post(url + "/estoque/entradas", json={"produto_id": produtos[4], "quantidade": "1"}).status_code == 201

    with fabrica() as db:
        # Mesmo com o saldo de volta ao valor inicial, a entrada anterior precisa ser respeitada.
        db.get(Estoque, (fazenda.id, uuid5(NAMESPACE_URL, "talhao.exemplo/produto/4"))).quantidade = Decimal("20")
        for _ in range(2):
            criar_exemplos(db, Contexto(None, "manual"))
        removidos = db.scalars(select(Auditoria.entidade).where(Auditoria.acao == "exemplo.retirar")).all()
        assert sorted(removidos) == ["estoque", "talhoes"]

    talhoes = {item["id"] for item in produtor.get(url + "/talhoes").json()}
    assert antigos["girassol"] not in talhoes
    assert {antigos["soja"], antigos["algodão"]} <= talhoes
    saldos = {item["produto_id"] for item in produtor.get(url + "/estoque").json()}
    assert produtos[3] not in saldos
    assert {produtos[4], produtos[5]} <= saldos


def test_seed_catalogo_com_fonte(sistema):
    produtor = entrar("produtor1")
    produto = produtor.get("/produtos", params={"busca": "Priori Xtra"}).json()[0]
    assert not produto["exemplo"]
    regras = produtor.get(f'/produtos/{produto["id"]}/regras').json()
    assert any(item["cultura"] == "milho" and item["fonte_url"].startswith("https://") and not item["revisada"] for item in regras)
    milho = produtor.get("/produtos", params={"busca": "Cercospora zeae-maydis", "cultura": "milho"}).json()
    soja = produtor.get("/produtos", params={"busca": "Cercospora zeae-maydis", "cultura": "soja"}).json()
    assert [item["nome_comercial"] for item in milho] == ["Priori Xtra"]
    assert soja == []


def test_bula_real_exige_conferencia_e_cultura_correta(sistema):
    fabrica, fazenda, cafe, _ = sistema
    produtor, agronomo = entrar("produtor1"), entrar("agronomo")
    with fabrica() as db:
        produto = db.scalar(select(Produto).where(Produto.registro_mapa == "04903"))
        milho = db.scalar(select(Talhao).where(Talhao.fazenda_id == fazenda.id, Talhao.cultura == "milho"))
    url = f"/fazendas/{fazenda.id}/estoque/entradas"
    assert produtor.post(url, json={"produto_id": str(produto.id), "quantidade": "1"}).status_code == 201
    errado = produtor.post("/aplicacoes", json=entrada(cafe, produto, dose="0.300", praga="Cercosporiose")).json()
    assert agronomo.post(f'/aplicacoes/{errado["id"]}/aprovar', json={"conferiu_bula": True}).status_code == 409
    plano = produtor.post("/aplicacoes", json=entrada(milho, produto, dose="0.300", praga="Cercosporiose")).json()
    rota = f'/aplicacoes/{plano["id"]}'
    assert agronomo.post(rota + "/aprovar").status_code == 422
    assert agronomo.post(rota + "/aprovar", json={"conferiu_bula": True}).status_code == 200
    assert produtor.post(rota + "/confirmar-execucao", json={"executada_em": hoje().isoformat()}).status_code == 200
    carencias = produtor.get(f"/dashboard/carencia?fazenda_id={fazenda.id}").json()
    assert next(item for item in carencias if item["talhao_id"] == str(milho.id))["data_fim"] == (hoje() + timedelta(days=42)).isoformat()
