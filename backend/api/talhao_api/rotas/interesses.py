from fastapi import APIRouter

from talhao_core.auditoria import Contexto
from talhao_core.esquemas import InteresseEntrada
from talhao_core.servicos import interesses
from ..deps import Banco

router = APIRouter(prefix="/interesses")


@router.post("", status_code=202)
def registrar(dados: InteresseEntrada, db: Banco):
    interesses.registrar(db, Contexto(None, "manual"), dados)
    return {"mensagem": "Recebemos seu interesse."}
