from decimal import Decimal
from uuid import NAMESPACE_URL, uuid5

from sqlalchemy import exists, select

from ..auditoria import auditar
from ..modelos import Aplicacao, Auditoria, Estoque, Fazenda, Ocorrencia, Produto, RegraBula, Talhao, Usuario
from ..seguranca import gerar_hash
from .catalogo_referencia import CATALOGO


FAZENDAS_EXEMPLO = (
    ("Miguel Costa", "Boa Vista", (
        ("café", "ferrugem", 1, "20"),
        ("milho", "lagarta-do-cartucho", 10, "0.5"),
    )),
    ("Lia Ribeiro", "Monte Verde", (
        ("soja", "crestamento-foliar", 6, "12"),
        ("cana-de-açúcar", "ferrugem-alaranjada", 7, "16"),
    )),
)

CULTURAS_DO_SEED_ANTIGO = (
    "milho", "soja", "cana-de-açúcar", "algodão", "feijão", "arroz irrigado", "trigo", "girassol",
)


def _id(valor):
    return uuid5(NAMESPACE_URL, f"talhao.exemplo/{valor}")


def _retirar_talhoes_antigos(db, ctx, indice, fazenda_id, mantidos):
    antigos = {_id(f"talhao/{indice}/{cultura}"): (f"Talhão de {cultura}", cultura)
               for cultura in CULTURAS_DO_SEED_ANTIGO}
    antigos.update({_id(f"talhao/{indice}/{numero}"): (f"Talhão {numero}", "café") for numero in range(1, 4)})
    consulta = select(Talhao).where(
        Talhao.fazenda_id == fazenda_id, Talhao.id.in_(antigos.keys() - mantidos),
        Talhao.area_ha == Decimal("2"), Talhao.variedade.is_(None), Talhao.ano_plantio.is_(None),
        ~exists().where(Aplicacao.talhao_id == Talhao.id),
        ~exists().where(Ocorrencia.talhao_id == Talhao.id),
    )
    for talhao in db.scalars(consulta):
        if (talhao.nome, talhao.cultura) == antigos[talhao.id]:
            db.delete(talhao)
            auditar(db, ctx, "exemplo.retirar", "talhoes", talhao.id,
                    antes={"exemplo": True, "nome": talhao.nome, "cultura": talhao.cultura})


def _retirar_estoque_antigo(db, ctx, fazenda_id, mantidos):
    saldos = {_id(f"produto/{numero}"): Decimal("0.5" if numero == 10 else "20") for numero in range(1, 11)}
    consulta = select(Estoque).join(Produto).where(
        Estoque.fazenda_id == fazenda_id, Estoque.produto_id.in_(saldos.keys() - mantidos), Produto.exemplo.is_(True),
        ~exists().where(Aplicacao.produto_id == Estoque.produto_id, Aplicacao.talhao_id == Talhao.id,
                        Talhao.fazenda_id == fazenda_id),
    )
    for item in db.scalars(consulta):
        if item.quantidade != saldos[item.produto_id]:
            continue
        chave = f"{fazenda_id}/{item.produto_id}"
        movimentado = db.scalar(select(exists().where(
            Auditoria.entidade == "estoque", Auditoria.entidade_id == chave,
            Auditoria.acao.in_(("estoque.entrada", "estoque.ajustar")),
        )))
        if not movimentado:
            db.delete(item)
            auditar(db, ctx, "exemplo.retirar", "estoque", chave,
                    antes={"exemplo": True, "quantidade": str(item.quantidade)})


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
    for indice, (produtor, fazenda, culturas) in enumerate(FAZENDAS_EXEMPLO, 1):
        pessoa_id, fazenda_id = _id(f"produtor/{indice}"), _id(f"fazenda/{indice}")
        inserir(Usuario, pessoa_id, id=pessoa_id, nome=produtor, email=f"produtor{indice}@talhao.test",
                senha_hash=gerar_hash("Talhao-demo-2026"), papel="produtor", cadastrado_por=agronomo)
        inserir(Fazenda, fazenda_id, id=fazenda_id, nome=fazenda, municipio="Varginha", uf="MG",
                produtor_id=pessoa_id, agronomo_id=agronomo)
        db.scalar(select(Fazenda.id).where(Fazenda.id == fazenda_id).with_for_update())
        talhoes_mantidos, produtos_mantidos = set(), set()
        for cultura, alvo, numero, saldo in culturas:
            talhao_id = _id(f"talhao/{indice}/" + ("1" if cultura == "café" else cultura))
            nome = "Talhão 1" if cultura == "café" else f"Talhão de {cultura}"
            inserir(Talhao, talhao_id, id=talhao_id, fazenda_id=fazenda_id, nome=nome,
                    cultura=cultura, area_ha=Decimal("2"))
            produto_id = _id(f"produto/{numero}")
            inserir(Produto, produto_id, id=produto_id, nome_comercial=f"Produto fictício {numero:02}",
                    ingrediente_ativo=f"Ingrediente fictício {numero:02}", unidade="L" if numero < 6 else "kg", exemplo=True)
            regra_id = _id(f"regra/{numero}" if cultura == "café" else f"regra/{numero}/{cultura}")
            inserir(RegraBula, regra_id, id=regra_id, produto_id=produto_id, cultura=cultura, praga=alvo,
                    dose_max_ha=Decimal("0.600"), max_aplicacoes=3, carencia_dias=15,
                    revisada=True, revisada_por=agronomo)
            removido = db.scalar(select(exists().where(
                Auditoria.entidade == "estoque", Auditoria.entidade_id == f"{fazenda_id}/{produto_id}",
                Auditoria.acao == "estoque.remover",
            )))
            if not removido:
                inserir(Estoque, (fazenda_id, produto_id), fazenda_id=fazenda_id, produto_id=produto_id,
                        quantidade=Decimal(saldo))
            talhoes_mantidos.add(talhao_id)
            produtos_mantidos.add(produto_id)
        _retirar_talhoes_antigos(db, ctx, indice, fazenda_id, talhoes_mantidos)
        _retirar_estoque_antigo(db, ctx, fazenda_id, produtos_mantidos)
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
