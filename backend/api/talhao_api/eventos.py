import asyncio
import json
import logging
from contextlib import asynccontextmanager, suppress
from uuid import UUID

import psycopg
from fastapi import APIRouter, HTTPException, Request
from sqlalchemy.engine import make_url
from sse_starlette.sse import EventSourceResponse
from starlette.concurrency import run_in_threadpool

from talhao_core.auditoria import Contexto
from talhao_core.config import settings
from talhao_core.db import SessionLocal
from talhao_core.servicos.acesso import ids_fazendas_visiveis
from .deps import resolver_usuario, token_sessao

router = APIRouter()
log = logging.getLogger(__name__)
SINCRONIZAR = object()


def distribuir(inscritos, dado):
    for fila in inscritos.copy():
        if fila.full():
            while not fila.empty():
                fila.get_nowait()
            fila.put_nowait(SINCRONIZAR)
        else:
            fila.put_nowait(dado)


async def escutar(inscritos):
    url = make_url(settings.database_url).set(drivername="postgresql")
    while True:
        try:
            async with await psycopg.AsyncConnection.connect(
                url.render_as_string(hide_password=False), autocommit=True, connect_timeout=3,
            ) as db:
                await db.execute("LISTEN talhao_eventos")
                distribuir(inscritos, SINCRONIZAR)
                async for aviso in db.notifies():
                    distribuir(inscritos, aviso.payload)
        except psycopg.Error:
            log.warning("Conexão de eventos indisponível. Tentando reconectar.")
            await asyncio.sleep(2)


@asynccontextmanager
async def lifespan(app):
    app.state.inscritos = set()
    tarefa = asyncio.create_task(escutar(app.state.inscritos))
    try:
        yield
    finally:
        tarefa.cancel()
        with suppress(asyncio.CancelledError):
            await tarefa


def fazendas_da_sessao(token):
    with SessionLocal() as db:
        usuario = resolver_usuario(db, token)
        return ids_fazendas_visiveis(db, Contexto(usuario.id, "manual"))


@router.get("/eventos")
async def eventos(request: Request):
    token = token_sessao(request)
    await run_in_threadpool(fazendas_da_sessao, token)

    async def transmitir():
        fila = asyncio.Queue(maxsize=128)
        inscritos = request.app.state.inscritos
        inscritos.add(fila)
        try:
            while True:
                try:
                    dado = await asyncio.wait_for(fila.get(), timeout=15)
                except TimeoutError:
                    dado = None
                try:
                    fazendas = await run_in_threadpool(fazendas_da_sessao, token)
                except HTTPException:
                    return
                if dado is SINCRONIZAR:
                    yield {"event": "sincronizar", "data": "{}"}
                elif dado is not None and UUID(json.loads(dado)["fazenda_id"]) in fazendas:
                    yield {"data": dado}
        finally:
            inscritos.discard(fila)

    return EventSourceResponse(transmitir(), ping=15)
