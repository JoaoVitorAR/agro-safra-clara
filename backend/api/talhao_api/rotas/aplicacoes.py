from typing import Literal
from uuid import UUID

from fastapi import APIRouter
from talhao_core.esquemas import AplicacaoEntrada, RecusaEntrada, Validacao
from talhao_core.servicos import aplicacoes
from ..deps import Banco, ContextoManual

router = APIRouter()


@router.post("/aplicacoes/validar", response_model=Validacao)
def validar(dados: AplicacaoEntrada, db: Banco, ctx: ContextoManual):
    return aplicacoes.validar(db, ctx, dados)


@router.post("/aplicacoes", status_code=201)
def registrar(dados: AplicacaoEntrada, db: Banco, ctx: ContextoManual):
    return aplicacoes.registrar(db, ctx, dados)


@router.get("/fazendas/{id}/aplicacoes")
def listar(id: UUID, db: Banco, ctx: ContextoManual,
           status: Literal["aprovada", "pendente", "recusada"] | None = None):
    return aplicacoes.listar(db, ctx, id, status)


@router.post("/aplicacoes/{id}/aprovar")
def aprovar(id: UUID, db: Banco, ctx: ContextoManual):
    return aplicacoes.aprovar(db, ctx, id)


@router.post("/aplicacoes/{id}/recusar")
def recusar(id: UUID, dados: RecusaEntrada, db: Banco, ctx: ContextoManual):
    return aplicacoes.recusar(db, ctx, id, dados.motivo)
