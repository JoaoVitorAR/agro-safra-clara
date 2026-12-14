from sqlalchemy import select

from ..auditoria import auditar
from ..modelos import Fazenda, Usuario
from .acesso import buscar, exigir_agronomo, filtro_fazenda, filtro_produtor


def listar(db, ctx):
    return db.scalars(select(Fazenda).where(filtro_fazenda(ctx)).order_by(Fazenda.nome)).all()


def criar(db, ctx, dados):
    exigir_agronomo(db, ctx)
    buscar(db.scalar(select(Usuario).where(Usuario.id == dados.produtor_id, filtro_produtor(ctx))))
    fazenda = Fazenda(**dados.model_dump(), agronomo_id=ctx.usuario_id)
    db.add(fazenda)
    db.flush()
    auditar(db, ctx, "fazenda.criar", "fazenda", fazenda.id, depois={"nome": fazenda.nome})
    db.commit()
    return fazenda
