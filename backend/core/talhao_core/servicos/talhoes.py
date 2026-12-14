from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from ..auditoria import auditar
from ..modelos import Talhao
from .acesso import ErroDominio, fazenda_visivel


def listar(db, ctx, fazenda_id):
    fazenda_visivel(db, ctx, fazenda_id)
    return db.scalars(select(Talhao).where(Talhao.fazenda_id == fazenda_id).order_by(Talhao.nome)).all()


def criar(db, ctx, fazenda_id, dados):
    fazenda_visivel(db, ctx, fazenda_id)
    talhao = Talhao(**dados.model_dump(), fazenda_id=fazenda_id)
    db.add(talhao)
    try:
        db.flush()
    except IntegrityError as erro:
        db.rollback()
        raise ErroDominio(409, "Já existe um talhão com esse nome.") from erro
    auditar(db, ctx, "talhao.criar", "talhao", talhao.id, depois={"nome": talhao.nome, "cultura": talhao.cultura})
    db.commit()
    return talhao
