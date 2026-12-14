from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import func, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from ..auditoria import Contexto, auditar
from ..config import settings
from ..esquemas import InteresseEntrada
from ..modelos import Interesse, Usuario
from .acesso import ErroDominio, buscar, exigir_agronomo


def registrar(db: Session, ctx: Contexto, dados: InteresseEntrada) -> None:
    email = settings.agronomo_interesses_email.strip().lower()
    responsavel = db.scalar(select(Usuario.id).where(
        func.lower(Usuario.email) == email, Usuario.papel == "agronomo", Usuario.ativo.is_(True),
    )) if email else None
    if responsavel is None:
        raise ErroDominio(503, "O formulário está temporariamente indisponível. Tente novamente mais tarde.")

    pedido = insert(Interesse).values(**dados.model_dump(), agronomo_id=responsavel, status="novo")
    pedido = pedido.on_conflict_do_nothing(
        index_elements=[Interesse.agronomo_id, Interesse.whatsapp], index_where=text("status = 'novo'"),
    ).returning(Interesse.id)
    interesse_id = db.scalar(pedido)
    if interesse_id is not None:
        auditar(db, ctx, "interesse.registrar", "interesse", interesse_id,
                depois={"status": "novo", "agronomo_id": str(responsavel)})
    db.commit()


def listar(db: Session, ctx: Contexto) -> list[Interesse]:
    exigir_agronomo(db, ctx)
    consulta = select(Interesse).where(Interesse.agronomo_id == ctx.usuario_id).order_by(
        (Interesse.status == "novo").desc(), Interesse.criado_em.desc(), Interesse.id.desc(),
    )
    return list(db.scalars(consulta))


def marcar_contatado(db: Session, ctx: Contexto, interesse_id: UUID) -> Interesse:
    exigir_agronomo(db, ctx)
    item = buscar(db.scalar(select(Interesse).where(
        Interesse.id == interesse_id, Interesse.agronomo_id == ctx.usuario_id,
    ).with_for_update()))
    if item.status == "novo":
        item.status = "contatado"
        item.contatado_em = datetime.now(timezone.utc)
        auditar(db, ctx, "interesse.contatar", "interesse", item.id,
                antes={"status": "novo"}, depois={"status": item.status, "agronomo_id": str(item.agronomo_id)})
        db.commit()
    return item
