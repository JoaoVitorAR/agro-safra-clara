from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

from .config import settings

hasher = PasswordHash.recommended()


def gerar_hash(senha: str) -> str:
    return hasher.hash(senha)


def conferir_senha(senha: str, senha_hash: str) -> bool:
    return hasher.verify(senha, senha_hash)


def criar_token(usuario_id: str, papel: str) -> str:
    expira = datetime.now(timezone.utc) + timedelta(hours=settings.jwt_expira_horas)
    return jwt.encode({"sub": usuario_id, "papel": papel, "exp": expira}, settings.jwt_secret, algorithm="HS256")


def ler_token(token: str) -> dict:
    return jwt.decode(token, settings.jwt_secret, algorithms=["HS256"], options={"require": ["sub", "exp"]})
