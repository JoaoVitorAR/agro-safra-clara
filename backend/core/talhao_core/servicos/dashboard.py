from decimal import Decimal

from sqlalchemy import func, select

from ..calendario import hoje
from ..modelos import Aplicacao, Estoque, Fazenda, Produto, Talhao
from .acesso import filtro_fazenda


def resumo(db, ctx):
    pendencias = db.execute(select(Fazenda.id, Fazenda.nome, func.count(Aplicacao.id))
        .select_from(Fazenda).join(Talhao, Talhao.fazenda_id == Fazenda.id)
        .join(Aplicacao, Aplicacao.talhao_id == Talhao.id)
        .where(filtro_fazenda(ctx), Aplicacao.status == "pendente")
        .group_by(Fazenda.id, Fazenda.nome).order_by(Fazenda.nome)).all()
    baixo = db.execute(select(Estoque, Produto, Fazenda.nome)
        .select_from(Estoque).join(Produto, Estoque.produto_id == Produto.id)
        .join(Fazenda, Estoque.fazenda_id == Fazenda.id)
        .where(filtro_fazenda(ctx), Estoque.quantidade < Decimal("1"))
        .order_by(Fazenda.nome, Produto.nome_comercial)).all()
    fim = hoje()
    inicio = fim.replace(day=1)
    por_origem = db.execute(select(Aplicacao.origem, func.count(Aplicacao.id))
        .join(Talhao).join(Fazenda)
        .where(filtro_fazenda(ctx), Aplicacao.executada_em.between(inicio, fim), Aplicacao.status != "recusada")
        .group_by(Aplicacao.origem)).all()
    return {
        "pendencias_por_fazenda": [{"fazenda_id": id, "nome": nome, "quantidade": n} for id, nome, n in pendencias],
        "estoque_baixo": [{"fazenda_id": item.fazenda_id, "fazenda_nome": fazenda,
                          "produto_id": produto.id, "nome_comercial": produto.nome_comercial,
                          "quantidade": str(item.quantidade), "unidade": produto.unidade} for item, produto, fazenda in baixo],
        "aplicacoes_por_origem": dict(por_origem),
    }
