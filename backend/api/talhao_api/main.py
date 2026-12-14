from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from talhao_core.config import settings
from talhao_core.db import sessao
from talhao_core.servicos.acesso import ErroDominio
from . import eventos
from .rotas import aplicacoes, auth, dashboard, fazendas, interesses

app = FastAPI(title="Talhão", lifespan=eventos.lifespan)
for modulo in (auth, fazendas, aplicacoes, dashboard, interesses, eventos):
    app.include_router(modulo.router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.cors_origens.split(",") if origin.strip()],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Content-Type", "Authorization"],
)


@app.exception_handler(ErroDominio)
async def erro_dominio(request: Request, erro: ErroDominio):
    return JSONResponse({"detail": str(erro)}, status_code=erro.status)


@app.get("/health")
def health(db: Session = Depends(sessao)):
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as erro:
        raise HTTPException(503, "Banco indisponível.") from erro
    return {"status": "ok"}
