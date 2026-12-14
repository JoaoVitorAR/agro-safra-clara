from decimal import Decimal
from uuid import NAMESPACE_URL, uuid5

from sqlalchemy import select

from ..auditoria import auditar
from ..modelos import Estoque, Fazenda, Produto, RegraBula, Talhao, Usuario
from ..seguranca import gerar_hash
from .catalogo_referencia import CATALOGO


CULTURAS_EXEMPLO = {
    "café": "ferrugem",
    "milho": "lagarta-do-cartucho",
    "soja": "crestamento-foliar",
    "cana-de-açúcar": "ferrugem-alaranjada",
    "algodão": "ramulose",
    "feijão": "antracnose",
    "arroz irrigado": "queima-das-bainhas",
    "trigo": "ferrugem-da-folha",
    "girassol": "mancha-de-alternaria",
}


def _id(valor):
    return uuid5(NAMESPACE_URL, f"talhao.exemplo/{valor}")


def criar_exemplos(db, ctx):
    def inserir(modelo, chave, *, referencia=False, **dados):
        if db.get(modelo, chave) is None:
            db.add(modelo(**dados))
            db.flush()
            acao = "catalogo.referenciar" if referencia else "exemplo.criar"
            auditar(db, ctx, acao, modelo.__tablename__, chave, depois={"exemplo": not referencia})

    agronomo = _id("agronomo")
    inserir(Usuario, agronomo, id=agronomo, nome="Ana Martins", email="agronomo@talhao.test",
            senha_hash=gerar_hash("Talhao-demo-2026"), papel="agronomo")
    for indice, (produtor, fazenda) in enumerate([("Miguel Costa", "Boa Vista"), ("Lia Ribeiro", "Monte Verde")], 1):
        pessoa_id, fazenda_id = _id(f"produtor/{indice}"), _id(f"fazenda/{indice}")
        inserir(Usuario, pessoa_id, id=pessoa_id, nome=produtor, email=f"produtor{indice}@talhao.test",
                senha_hash=gerar_hash("Talhao-demo-2026"), papel="produtor", cadastrado_por=agronomo)
        inserir(Fazenda, fazenda_id, id=fazenda_id, nome=fazenda, municipio="Varginha", uf="MG",
                produtor_id=pessoa_id, agronomo_id=agronomo)
        for numero in range(1, 4):
            chave = _id(f"talhao/{indice}/{numero}")
            inserir(Talhao, chave, id=chave, fazenda_id=fazenda_id, nome=f"Talhão {numero}", area_ha=Decimal("2"))
        for cultura in CULTURAS_EXEMPLO:
            if cultura == "café":
                continue
            chave = _id(f"talhao/{indice}/{cultura}")
            inserir(Talhao, chave, id=chave, fazenda_id=fazenda_id, nome=f"Talhão de {cultura}",
                    cultura=cultura, area_ha=Decimal("2"))
    for numero in range(1, 11):
        produto_id, regra_id = _id(f"produto/{numero}"), _id(f"regra/{numero}")
        inserir(Produto, produto_id, id=produto_id, nome_comercial=f"Produto fictício {numero:02}",
                ingrediente_ativo=f"Ingrediente fictício {numero:02}", unidade="L" if numero < 6 else "kg", exemplo=True)
        inserir(RegraBula, regra_id, id=regra_id, produto_id=produto_id, cultura="café", praga="ferrugem",
                dose_max_ha=Decimal("0.600"), max_aplicacoes=3, carencia_dias=15, revisada=numero != 2,
                revisada_por=agronomo if numero != 2 else None)
        if numero == 1:
            for cultura, alvo in CULTURAS_EXEMPLO.items():
                if cultura == "café":
                    continue
                chave = _id(f"regra/{numero}/{cultura}")
                inserir(RegraBula, chave, id=chave, produto_id=produto_id, cultura=cultura, praga=alvo,
                        dose_max_ha=Decimal("0.600"), max_aplicacoes=3, carencia_dias=15,
                        revisada=True, revisada_por=agronomo)
        for indice in (1, 2):
            fazenda_id = _id(f"fazenda/{indice}")
            inserir(Estoque, (fazenda_id, produto_id), fazenda_id=fazenda_id, produto_id=produto_id,
                    quantidade=Decimal("0.5") if numero == 10 else Decimal("20"))
    for referencia in CATALOGO:
        produto_id = db.scalar(select(Produto.id).where(Produto.registro_mapa == referencia.registro))
        if produto_id is None:
            produto_id = _id(f"catalogo/{referencia.registro}")
            inserir(Produto, produto_id, id=produto_id, referencia=True, exemplo=False,
                    nome_comercial=referencia.nome, ingrediente_ativo=referencia.ativo,
                    registro_mapa=referencia.registro, fabricante="Syngenta Proteção de Cultivos", unidade="L")
        for alvo in referencia.alvos:
            existente = db.scalar(select(RegraBula.id).where(
                RegraBula.produto_id == produto_id, RegraBula.cultura == alvo.cultura, RegraBula.praga == alvo.praga,
            ))
            if existente is None:
                chave = _id(f"catalogo/{referencia.registro}/{alvo.cultura}/{alvo.praga}")
                inserir(RegraBula, chave, id=chave, produto_id=produto_id, referencia=True,
                        cultura=alvo.cultura, praga=alvo.praga, alvo_cientifico=alvo.cientifico,
                        dose_max_ha=Decimal(alvo.maximo_litros), dose_bula=alvo.dose_bula,
                        carencia_dias=alvo.carencia_dias, limite_bula=alvo.limite_bula,
                        pagina_bula=alvo.pagina, fonte_url=referencia.fonte, revisada=False)
    db.commit()
