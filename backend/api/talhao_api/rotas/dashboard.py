from uuid import UUID

from fastapi import APIRouter
from talhao_core.calendario import hoje
from talhao_core.servicos import carencia, dashboard
from ..deps import Banco, ContextoManual

router = APIRouter(prefix="/dashboard")


@router.get("/resumo")
def resumo(db: Banco, ctx: ContextoManual):
    return dashboard.resumo(db, ctx)


@router.get("/carencia")
def consultar_carencia(fazenda_id: UUID, db: Banco, ctx: ContextoManual):
    return carencia.resumo(db, ctx, fazenda_id, hoje())
