from uuid import UUID
from fastapi import APIRouter, Response

from talhao_core.esquemas import AjusteEstoque, Cultura, EntradaEstoque, FazendaEntrada, OcorrenciaEntrada, ProdutorEntrada, TalhaoEntrada
from talhao_core.servicos import estoque, fazendas, ocorrencias, produtos, talhoes, usuarios
from ..deps import Banco, ContextoManual
from .auth import UsuarioSaida

router = APIRouter()


@router.get("/usuarios", response_model=list[UsuarioSaida])
def listar_produtores(db: Banco, ctx: ContextoManual):
    return usuarios.listar(db, ctx)


@router.post("/usuarios", response_model=UsuarioSaida, status_code=201)
def criar_produtor(dados: ProdutorEntrada, db: Banco, ctx: ContextoManual):
    return usuarios.criar(db, ctx, dados)


@router.get("/fazendas")
def listar_fazendas(db: Banco, ctx: ContextoManual):
    return fazendas.listar(db, ctx)


@router.post("/fazendas", status_code=201)
def criar_fazenda(dados: FazendaEntrada, db: Banco, ctx: ContextoManual):
    return fazendas.criar(db, ctx, dados)


@router.get("/fazendas/{id}/talhoes")
def listar_talhoes(id: UUID, db: Banco, ctx: ContextoManual):
    return talhoes.listar(db, ctx, id)


@router.post("/fazendas/{id}/talhoes", status_code=201)
def criar_talhao(id: UUID, dados: TalhaoEntrada, db: Banco, ctx: ContextoManual):
    return talhoes.criar(db, ctx, id, dados)


@router.get("/produtos")
def listar_produtos(db: Banco, ctx: ContextoManual, busca: str = "", cultura: Cultura | None = None):
    return produtos.listar(db, ctx, busca.strip(), cultura)


@router.get("/produtos/{id}/regras")
def listar_regras(id: UUID, db: Banco, ctx: ContextoManual):
    return produtos.regras(db, ctx, id)


@router.get("/fazendas/{id}/estoque")
def listar_estoque(id: UUID, db: Banco, ctx: ContextoManual):
    return estoque.listar(db, ctx, id)


@router.post("/fazendas/{id}/estoque/entradas", status_code=201)
def criar_entrada(id: UUID, dados: EntradaEstoque, db: Banco, ctx: ContextoManual):
    return estoque.registrar_entrada(db, ctx, id, dados)


@router.patch("/fazendas/{id}/estoque/{produto_id}", status_code=204, response_class=Response)
def ajustar_estoque(id: UUID, produto_id: UUID, dados: AjusteEstoque, db: Banco, ctx: ContextoManual):
    estoque.ajustar(db, ctx, id, produto_id, dados)


@router.delete("/fazendas/{id}/estoque/{produto_id}", status_code=204, response_class=Response)
def remover_do_estoque(id: UUID, produto_id: UUID, db: Banco, ctx: ContextoManual):
    estoque.remover(db, ctx, id, produto_id)


@router.get("/fazendas/{id}/ocorrencias")
def listar_ocorrencias(id: UUID, db: Banco, ctx: ContextoManual):
    return ocorrencias.listar(db, ctx, id)


@router.post("/fazendas/{id}/ocorrencias", status_code=201)
def criar_ocorrencia(id: UUID, dados: OcorrenciaEntrada, db: Banco, ctx: ContextoManual):
    return ocorrencias.registrar(db, ctx, id, dados)
