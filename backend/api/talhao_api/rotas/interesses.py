from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Response
from pydantic import BaseModel, ConfigDict

from talhao_core.auditoria import Contexto
from talhao_core.esquemas import InteresseEntrada
from talhao_core.servicos import interesses
from ..deps import Banco, ContextoManual

router = APIRouter(prefix="/interesses")


class InteresseSaida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    nome: str
    whatsapp: str
    municipio: str | None
    uf: str | None
    status: Literal["novo", "contatado"]
    criado_em: datetime
    contatado_em: datetime | None


@router.post("", status_code=202)
def registrar(dados: InteresseEntrada, db: Banco):
    interesses.registrar(db, Contexto(None, "manual"), dados)
    return {"mensagem": "Recebemos seu interesse."}


@router.get("", response_model=list[InteresseSaida])
def listar(db: Banco, ctx: ContextoManual, resposta: Response):
    resposta.headers["Cache-Control"] = "no-store"
    return interesses.listar(db, ctx)


@router.post("/{interesse_id}/contatar", response_model=InteresseSaida)
def contatar(interesse_id: UUID, db: Banco, ctx: ContextoManual, resposta: Response):
    resposta.headers["Cache-Control"] = "no-store"
    return interesses.marcar_contatado(db, ctx, interesse_id)
