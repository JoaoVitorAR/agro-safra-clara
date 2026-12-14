from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, Request
from jwt import InvalidTokenError
from sqlalchemy.orm import Session

from talhao_core.auditoria import Contexto
from talhao_core.db import sessao
from talhao_core.modelos import Usuario
from talhao_core.seguranca import ler_token

Banco = Annotated[Session, Depends(sessao)]


def token_sessao(request: Request) -> str:
    cabecalho = request.headers.get("Authorization", "")
    tipo, _, bearer = cabecalho.partition(" ")
    token = request.cookies.get("talhao_token") or (bearer.strip() if tipo.lower() == "bearer" else "")
    if not token:
        raise HTTPException(401, "Faça login para continuar.")
    return token


def resolver_usuario(db: Session, token: str) -> Usuario:
    try:
        id = UUID(ler_token(token)["sub"])
    except (InvalidTokenError, ValueError) as erro:
        raise HTTPException(401, "Sessão expirada. Faça login de novo.") from erro
    usuario = db.get(Usuario, id)
    if usuario is None or not usuario.ativo:
        raise HTTPException(401, "Usuário inativo.")
    return usuario


def usuario_atual(request: Request, db: Banco) -> Usuario:
    return resolver_usuario(db, token_sessao(request))


def contexto_manual(usuario: Annotated[Usuario, Depends(usuario_atual)]) -> Contexto:
    return Contexto(usuario.id, "manual")


ContextoManual = Annotated[Contexto, Depends(contexto_manual)]
