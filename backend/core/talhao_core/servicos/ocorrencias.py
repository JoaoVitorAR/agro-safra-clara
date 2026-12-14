from sqlalchemy import select

from ..auditoria import auditar
from ..calendario import hoje
from ..modelos import Ocorrencia, Talhao
from .acesso import ErroDominio, fazenda_visivel, talhao_visivel


def listar(db, ctx, fazenda_id):
    fazenda_visivel(db, ctx, fazenda_id)
    return db.scalars(select(Ocorrencia).join(Talhao).where(Talhao.fazenda_id == fazenda_id)
                      .order_by(Ocorrencia.observada_em.desc(), Ocorrencia.id)).all()


def registrar(db, ctx, fazenda_id, dados):
    fazenda_visivel(db, ctx, fazenda_id)
    talhao = talhao_visivel(db, ctx, dados.talhao_id)
    if talhao.fazenda_id != fazenda_id:
        raise ErroDominio(404, "Recurso não encontrado.")
    if dados.observada_em > hoje():
        raise ErroDominio(422, "A data da ocorrência deve ser hoje ou anterior.")
    item = Ocorrencia(**dados.model_dump(), origem=ctx.origem, criado_por=ctx.usuario_id)
    db.add(item)
    db.flush()
    auditar(db, ctx, "ocorrencia.criar", "ocorrencia", item.id, depois={"praga": item.praga})
    db.commit()
    return item
