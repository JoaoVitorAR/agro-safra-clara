from sqlalchemy import exists, or_, select

from ..modelos import Fazenda, Talhao, Usuario


class ErroDominio(Exception):
    def __init__(self, status: int, mensagem: str):
        self.status = status
        super().__init__(mensagem)


def buscar(item):
    if item is None:
        raise ErroDominio(404, "Recurso não encontrado.")
    return item


def filtro_fazenda(ctx):
    return or_(Fazenda.produtor_id == ctx.usuario_id, Fazenda.agronomo_id == ctx.usuario_id)


def fazenda_visivel(db, ctx, fazenda_id, *, bloquear=False):
    consulta = select(Fazenda).where(Fazenda.id == fazenda_id, filtro_fazenda(ctx))
    if bloquear:
        consulta = consulta.with_for_update()
    return buscar(db.scalar(consulta))


def talhao_visivel(db, ctx, talhao_id):
    return buscar(db.scalar(select(Talhao).join(Fazenda).where(Talhao.id == talhao_id, filtro_fazenda(ctx))))


def ids_fazendas_visiveis(db, ctx):
    return set(db.scalars(select(Fazenda.id).where(filtro_fazenda(ctx))))


def filtro_produtor(ctx):
    atende = exists().where(Fazenda.produtor_id == Usuario.id, Fazenda.agronomo_id == ctx.usuario_id)
    return (Usuario.papel == "produtor") & or_(Usuario.cadastrado_por == ctx.usuario_id, atende)


def exigir_agronomo(db, ctx):
    usuario = buscar(db.get(Usuario, ctx.usuario_id))
    if usuario.papel != "agronomo":
        raise ErroDominio(403, "Ação permitida só para agrônomo.")
