from decimal import Decimal

from sqlalchemy import select

from ..auditoria import auditar
from ..modelos import Estoque, Produto
from .acesso import buscar, fazenda_visivel


def listar(db, ctx, fazenda_id):
    fazenda_visivel(db, ctx, fazenda_id)
    consulta = select(Estoque, Produto).join(Produto).where(Estoque.fazenda_id == fazenda_id).order_by(Produto.nome_comercial)
    return [{"fazenda_id": item.fazenda_id, "produto_id": item.produto_id, "quantidade": str(item.quantidade),
             "nome_comercial": produto.nome_comercial, "unidade": produto.unidade}
            for item, produto in db.execute(consulta)]


def registrar_entrada(db, ctx, fazenda_id, dados):
    fazenda_visivel(db, ctx, fazenda_id, bloquear=True)
    produto = buscar(db.get(Produto, dados.produto_id))
    item = db.get(Estoque, (fazenda_id, produto.id))
    if item is None:
        item = Estoque(fazenda_id=fazenda_id, produto_id=produto.id, quantidade=Decimal(0))
        db.add(item)
    anterior = item.quantidade
    item.quantidade += dados.quantidade
    auditar(db, ctx, "estoque.entrada", "estoque", f"{fazenda_id}/{produto.id}",
            {"quantidade": str(anterior)}, {"quantidade": str(item.quantidade)})
    db.commit()
    return item


def ajustar(db, ctx, fazenda_id, produto_id, dados):
    fazenda_visivel(db, ctx, fazenda_id, bloquear=True)
    item = buscar(db.get(Estoque, (fazenda_id, produto_id)))
    if item.quantidade != dados.quantidade:
        anterior = item.quantidade
        item.quantidade = dados.quantidade
        auditar(db, ctx, "estoque.ajustar", "estoque", f"{fazenda_id}/{produto_id}",
                antes={"quantidade": str(anterior)}, depois={"quantidade": str(item.quantidade)})
        db.commit()


def remover(db, ctx, fazenda_id, produto_id):
    fazenda_visivel(db, ctx, fazenda_id, bloquear=True)
    item = buscar(db.get(Estoque, (fazenda_id, produto_id)))
    db.delete(item)
    auditar(db, ctx, "estoque.remover", "estoque", f"{fazenda_id}/{produto_id}",
            antes={"quantidade": str(item.quantidade)})
    db.commit()
