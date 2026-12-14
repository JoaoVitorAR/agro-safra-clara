from sqlalchemy import func, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from ..auditoria import Contexto, auditar
from ..config import settings
from ..esquemas import InteresseEntrada
from ..modelos import Interesse, Usuario
from .acesso import ErroDominio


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
