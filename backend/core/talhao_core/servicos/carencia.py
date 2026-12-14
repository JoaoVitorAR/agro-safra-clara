from datetime import timedelta

from sqlalchemy import select

from ..modelos import Aplicacao
from . import talhoes
from .aplicacoes import regra_correspondente


def resumo(db, ctx, fazenda_id, hoje):
    lista = talhoes.listar(db, ctx, fazenda_id)
    aplicacoes = db.scalars(select(Aplicacao).where(
        Aplicacao.talhao_id.in_([item.id for item in lista]), Aplicacao.status.in_(["aprovada", "pendente"]),
        Aplicacao.executada_em.is_not(None),
    )).all()
    datas = {}
    indeterminados = set()
    culturas = {talhao.id: talhao.cultura for talhao in lista}
    for item in aplicacoes:
        regra = regra_correspondente(db, item.produto_id, culturas[item.talhao_id], item.praga_alvo)
        conferida_no_plano = item.planejada and item.revisado_por is not None and regra and regra.fonte_url
        if regra is None or not (regra.revisada or conferida_no_plano):
            indeterminados.add(item.talhao_id)
            continue
        fim = item.executada_em + timedelta(days=regra.carencia_dias)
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
