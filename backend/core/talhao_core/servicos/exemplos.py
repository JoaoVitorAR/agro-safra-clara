from decimal import Decimal
from uuid import NAMESPACE_URL, uuid5

from ..auditoria import auditar
from ..modelos import Estoque, Fazenda, Produto, RegraBula, Talhao, Usuario
from ..seguranca import gerar_hash


def _id(valor):
    return uuid5(NAMESPACE_URL, f"talhao.exemplo/{valor}")


def criar_exemplos(db, ctx):
    def inserir(modelo, chave, **dados):
        if db.get(modelo, chave) is None:
            db.add(modelo(**dados))
            db.flush()
            auditar(db, ctx, "exemplo.criar", modelo.__tablename__, chave, depois={"exemplo": True})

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
    for numero in range(1, 11):
        produto_id, regra_id = _id(f"produto/{numero}"), _id(f"regra/{numero}")
        inserir(Produto, produto_id, id=produto_id, nome_comercial=f"Produto fictício {numero:02}",
                ingrediente_ativo=f"Ingrediente fictício {numero:02}", unidade="L" if numero < 6 else "kg", exemplo=True)
        inserir(RegraBula, regra_id, id=regra_id, produto_id=produto_id, cultura="café", praga="ferrugem",
                dose_max_ha=Decimal("0.600"), max_aplicacoes=3, carencia_dias=15, revisada=numero != 2,
                revisada_por=agronomo if numero != 2 else None)
        for indice in (1, 2):
            fazenda_id = _id(f"fazenda/{indice}")
            inserir(Estoque, (fazenda_id, produto_id), fazenda_id=fazenda_id, produto_id=produto_id,
                    quantidade=Decimal("0.5") if numero == 10 else Decimal("20"))
    db.commit()
