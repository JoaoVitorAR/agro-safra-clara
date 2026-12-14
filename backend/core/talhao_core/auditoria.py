from dataclasses import dataclass
from typing import Literal
from uuid import UUID

from sqlalchemy.orm import Session

from .modelos import Auditoria


@dataclass(frozen=True)
class Contexto:
    usuario_id: UUID | None
    origem: Literal["manual", "agente"]
    ferramenta: str | None = None


def auditar(db: Session, ctx: Contexto, acao: str, entidade: str, entidade_id, antes=None, depois=None):
    db.add(Auditoria(
        usuario_id=ctx.usuario_id, origem=ctx.origem, ferramenta=ctx.ferramenta,
        acao=acao, entidade=entidade, entidade_id=str(entidade_id), antes=antes, depois=depois,
    ))
