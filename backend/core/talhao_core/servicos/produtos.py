from sqlalchemy import or_, select

from ..modelos import Produto, RegraBula
from .acesso import buscar


def listar(db, ctx, busca):
    consulta = select(Produto).order_by(Produto.nome_comercial)
    if busca:
        consulta = consulta.where(or_(Produto.nome_comercial.icontains(busca, autoescape=True),
                                     Produto.ingrediente_ativo.icontains(busca, autoescape=True)))
    return db.scalars(consulta).all()


def regras(db, ctx, produto_id):
    buscar(db.get(Produto, produto_id))
    return db.scalars(select(RegraBula).where(RegraBula.produto_id == produto_id).order_by(RegraBula.praga)).all()
