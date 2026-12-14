from datetime import timedelta

from sqlalchemy import select

from ..modelos import Aplicacao
from . import talhoes
from .aplicacoes import regra_correspondente


def resumo(db, ctx, fazenda_id, hoje):
    lista = talhoes.listar(db, ctx, fazenda_id)
    aplicacoes = db.scalars(select(Aplicacao).where(
        Aplicacao.talhao_id.in_([item.id for item in lista]), Aplicacao.status.in_(["aprovada", "pendente"]),
    )).all()
    datas = {}
    indeterminados = set()
    for item in aplicacoes:
        regra = regra_correspondente(db, item.produto_id, item.praga_alvo)
        if regra is None or not regra.revisada:
            indeterminados.add(item.talhao_id)
            continue
        fim = item.data_aplicacao + timedelta(days=regra.carencia_dias)
        datas[item.talhao_id] = max(datas.get(item.talhao_id, fim), fim)

    resultado = []
    for item in lista:
        fim = datas.get(item.id)
        if item.id in indeterminados:
            fim, situacao = None, "indeterminada"
        elif fim is None:
            situacao = "sem_aplicacoes"
        else:
            situacao = "em_carencia" if fim > hoje else "encerrada"
        resultado.append({"talhao_id": item.id, "nome": item.nome, "situacao": situacao, "data_fim": fim})
    return resultado
