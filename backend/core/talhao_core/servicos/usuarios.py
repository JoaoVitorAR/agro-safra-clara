from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from ..auditoria import auditar
from ..modelos import Usuario
from ..seguranca import conferir_senha, gerar_hash
from .acesso import ErroDominio, exigir_agronomo, filtro_produtor


def autenticar(db, email, senha):
    usuario = db.scalar(select(Usuario).where(func.lower(Usuario.email) == email.strip().lower()))
    if usuario and usuario.ativo and conferir_senha(senha, usuario.senha_hash):
        return usuario
    return None


def listar(db, ctx):
    exigir_agronomo(db, ctx)
    return db.scalars(select(Usuario).where(filtro_produtor(ctx)).order_by(Usuario.nome)).all()


def criar(db, ctx, dados):
    exigir_agronomo(db, ctx)
    usuario = Usuario(nome=dados.nome, email=dados.email.lower(), senha_hash=gerar_hash(dados.senha),
                      papel="produtor", cadastrado_por=ctx.usuario_id)
    db.add(usuario)
    try:
        db.flush()
    except IntegrityError as erro:
        db.rollback()
        raise ErroDominio(409, "E-mail já cadastrado.") from erro
    auditar(db, ctx, "produtor.criar", "usuario", usuario.id, depois={"nome": usuario.nome})
    db.commit()
    return usuario
