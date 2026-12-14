from sqlalchemy import exists, or_, select

from ..modelos import Produto, RegraBula
from .acesso import buscar


def listar(db, ctx, busca, cultura=None):
    consulta = select(Produto).order_by(Produto.nome_comercial)
    if cultura:
        consulta = consulta.where(exists().where(RegraBula.produto_id == Produto.id, RegraBula.cultura == cultura))
    if busca:
        alvo = exists().where(RegraBula.produto_id == Produto.id, or_(
            RegraBula.praga.icontains(busca, autoescape=True),
            RegraBula.alvo_cientifico.icontains(busca, autoescape=True),
        ))
        if cultura:
            alvo = alvo.where(RegraBula.cultura == cultura)
        consulta = consulta.where(or_(Produto.nome_comercial.icontains(busca, autoescape=True),
                                     Produto.ingrediente_ativo.icontains(busca, autoescape=True), alvo))
    return db.scalars(consulta).all()


def regras(db, ctx, produto_id):
    buscar(db.get(Produto, produto_id))
    return db.scalars(select(RegraBula).where(RegraBula.produto_id == produto_id).order_by(RegraBula.praga)).all()
