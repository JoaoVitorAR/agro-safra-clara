from typing import Annotated
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict

from talhao_core.config import settings
from talhao_core.esquemas import LoginEntrada
from talhao_core.modelos import Usuario
from talhao_core.seguranca import criar_token
from talhao_core.servicos import usuarios
from ..deps import Banco, usuario_atual

router = APIRouter(prefix="/auth")


class UsuarioSaida(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    nome: str
    email: str
    papel: str
    ativo: bool


@router.post("/login", response_model=UsuarioSaida)
def login(dados: LoginEntrada, resposta: Response, db: Banco):
    usuario = usuarios.autenticar(db, dados.email, dados.senha)
    if usuario is None:
        raise HTTPException(401, "E-mail ou senha incorretos.")
    if len(settings.jwt_secret) < 32:
        raise HTTPException(503, "Configure JWT_SECRET no ambiente local.")
    resposta.set_cookie("talhao_token", criar_token(str(usuario.id), usuario.papel), httponly=True,
                        secure=settings.cookie_secure, samesite="lax", max_age=settings.jwt_expira_horas * 3600)
    return usuario


@router.post("/logout", status_code=204)
def logout():
    resposta = Response(status_code=204)
    resposta.delete_cookie("talhao_token", secure=settings.cookie_secure, httponly=True, samesite="lax")
    return resposta


@router.get("/me", response_model=UsuarioSaida)
def me(usuario: Annotated[Usuario, Depends(usuario_atual)]):
    return usuario
