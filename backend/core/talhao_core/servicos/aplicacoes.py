from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_CEILING

from sqlalchemy import func, select

from ..auditoria import auditar
from ..calendario import hoje
from ..esquemas import Validacao
from ..modelos import Aplicacao, Estoque, Produto, RegraBula, Talhao
from .acesso import ErroDominio, buscar, exigir_agronomo, fazenda_visivel, talhao_visivel


def regra_correspondente(db, produto_id, cultura, praga):
    if not praga or not praga.strip():
        return None
    return db.scalar(select(RegraBula).where(
        RegraBula.produto_id == produto_id, RegraBula.cultura == cultura,
        (func.lower(RegraBula.praga) == praga.strip().lower())
        | (func.lower(RegraBula.alvo_cientifico) == praga.strip().lower()),
    ))


def quantidade_consumida(dose, area):
    return (dose * area).quantize(Decimal("0.001"), rounding=ROUND_CEILING)


def excede_limite(db, talhao_id, produto_id, data_aplicacao, limite):
    margem = timedelta(days=364)
    datas = db.scalars(select(Aplicacao.executada_em).where(
        Aplicacao.talhao_id == talhao_id, Aplicacao.produto_id == produto_id,
        Aplicacao.status == "aprovada",
        Aplicacao.executada_em.between(data_aplicacao - margem, data_aplicacao + margem),
    )).all()
    fins = {data_aplicacao, *(dia for dia in datas if dia > data_aplicacao)}
    return any(1 + sum(fim - margem <= dia <= fim for dia in datas) > limite for fim in fins)


def _validar(db, talhao, produto, dados, saldo):
    if dados.data_aplicacao < hoje():
        raise ErroDominio(422, "A data prevista deve ser hoje ou posterior.")
    motivos = []
    regra = regra_correspondente(db, produto.id, talhao.cultura, dados.praga_alvo)
    if not dados.praga_alvo or not dados.praga_alvo.strip():
        motivos.append("Praga alvo não informada.")
    elif regra is None:
        motivos.append(f"Alvo não consta no catálogo para {talhao.cultura} e este produto.")
    if regra is not None:
        if not regra.revisada:
            motivos.append("Regra da bula ainda não revisada pelo agrônomo.")
        if dados.dose_ha > regra.dose_max_ha:
            motivos.append(f"Dose acima da bula: {dados.dose_ha} {produto.unidade}/ha para um máximo de {regra.dose_max_ha} {produto.unidade}/ha.")
        if regra.max_aplicacoes is not None and excede_limite(
            db, talhao.id, produto.id, dados.data_aplicacao, regra.max_aplicacoes,
        ):
            motivos.append("Número máximo de aplicações na janela de 365 dias excedido.")
    if quantidade_consumida(dados.dose_ha, talhao.area_ha) > (saldo.quantidade if saldo else 0):
        motivos.append("Estoque insuficiente.")
    return Validacao(aprovada=not motivos, motivos_pendencia=motivos)


def validar(db, ctx, dados):
    talhao = talhao_visivel(db, ctx, dados.talhao_id)
    produto = buscar(db.get(Produto, dados.produto_id))
    return _validar(db, talhao, produto, dados, db.get(Estoque, (talhao.fazenda_id, produto.id)))


def registrar(db, ctx, dados):
    talhao = talhao_visivel(db, ctx, dados.talhao_id)
    fazenda_visivel(db, ctx, talhao.fazenda_id, bloquear=True)
    produto = buscar(db.get(Produto, dados.produto_id))
    saldo = db.get(Estoque, (talhao.fazenda_id, produto.id))
    resultado = _validar(db, talhao, produto, dados, saldo)
    aplicacao = Aplicacao(**dados.model_dump(), origem=ctx.origem, criado_por=ctx.usuario_id,
                          planejada=True, executada_em=None, status="pendente",
                          motivos_pendencia=resultado.motivos_pendencia)
    db.add(aplicacao)
    db.flush()
    auditar(db, ctx, "aplicacao.criar", "aplicacao", aplicacao.id,
            depois={"status": aplicacao.status, "data_prevista": dados.data_aplicacao.isoformat(),
                    "motivos": aplicacao.motivos_pendencia})
    db.commit()
    return aplicacao


def _local_e_aplicacao(db, ctx, aplicacao_id):
    local = db.execute(select(Talhao.id, Talhao.fazenda_id).join(Aplicacao).where(Aplicacao.id == aplicacao_id)).first()
    buscar(local)
    fazenda_visivel(db, ctx, local.fazenda_id, bloquear=True)
    return local, buscar(db.get(Aplicacao, aplicacao_id))


def _consumo(db, local, aplicacao):
    talhao = db.get(Talhao, local.id)
    saldo = db.get(Estoque, (local.fazenda_id, aplicacao.produto_id))
    debito = quantidade_consumida(aplicacao.dose_ha, talhao.area_ha)
    if saldo is None or debito > saldo.quantidade:
        raise ErroDominio(409, "Estoque insuficiente para a aplicação.")
    return saldo, debito


def _decidir(db, ctx, aplicacao_id, motivo, conferiu_bula=False):
    local, aplicacao = _local_e_aplicacao(db, ctx, aplicacao_id)
    exigir_agronomo(db, ctx)
    if aplicacao.status != "pendente":
        raise ErroDominio(409, "A aplicação já foi revisada.")
    debito = Decimal(0)
    if motivo is None:
        if aplicacao.planejada and aplicacao.data_aplicacao < hoje():
            raise ErroDominio(409, "A data prevista passou. Solicite um novo planejamento.")
        produto = buscar(db.get(Produto, aplicacao.produto_id))
        if aplicacao.planejada and not produto.exemplo:
            talhao = db.get(Talhao, local.id)
            regra = regra_correspondente(db, produto.id, talhao.cultura, aplicacao.praga_alvo)
            if regra is None or not regra.fonte_url or aplicacao.dose_ha > regra.dose_max_ha:
                raise ErroDominio(409, "O plano precisa corresponder a uma bula consultável e estar dentro do limite de dose cadastrado.")
            if not conferiu_bula:
                raise ErroDominio(422, "Confirme a conferência da bula completa e do receituário agronômico.")
        saldo, quantidade = _consumo(db, local, aplicacao)
        if not aplicacao.planejada:
            debito = quantidade
            saldo.quantidade -= debito
    aplicacao.status = "recusada" if motivo is not None else "aprovada"
    aplicacao.motivo_recusa = motivo
    aplicacao.revisado_por = ctx.usuario_id
    aplicacao.revisado_em = datetime.now(timezone.utc)
    acao = "aplicacao.recusar" if motivo is not None else "aplicacao.aprovar"
    auditar(db, ctx, acao, "aplicacao", aplicacao.id, {"status": "pendente"},
            {"status": aplicacao.status, "motivo_recusa": motivo, "debito": str(debito),
             "conferiu_bula": motivo is None and conferiu_bula})
    db.commit()
    return aplicacao


def aprovar(db, ctx, aplicacao_id, conferiu_bula=False):
    return _decidir(db, ctx, aplicacao_id, None, conferiu_bula)


def confirmar_execucao(db, ctx, aplicacao_id, executada_em):
    local, aplicacao = _local_e_aplicacao(db, ctx, aplicacao_id)
    if not aplicacao.planejada or aplicacao.status != "aprovada" or aplicacao.revisado_em is None:
        raise ErroDominio(409, "A execução exige um planejamento aprovado.")
    if aplicacao.executada_em is not None:
        raise ErroDominio(409, "A execução já foi confirmada.")
    primeira_data = max(aplicacao.data_aplicacao, hoje(aplicacao.revisado_em))
    if not primeira_data <= executada_em <= hoje():
        raise ErroDominio(422, "A execução deve estar entre a data autorizada e hoje.")
    saldo, debito = _consumo(db, local, aplicacao)
    saldo.quantidade -= debito
    aplicacao.executada_em = executada_em
    auditar(db, ctx, "aplicacao.executar", "aplicacao", aplicacao.id,
            antes={"executada_em": None},
            depois={"executada_em": executada_em.isoformat(), "debito": str(debito)})
    db.commit()
    return aplicacao


def recusar(db, ctx, aplicacao_id, motivo):
    if not motivo.strip():
        raise ErroDominio(422, "Informe o motivo da recusa.")
    return _decidir(db, ctx, aplicacao_id, motivo.strip())


def listar(db, ctx, fazenda_id, status=None):
    fazenda_visivel(db, ctx, fazenda_id)
    consulta = select(Aplicacao).join(Talhao).where(Talhao.fazenda_id == fazenda_id)
    if status:
        consulta = consulta.where(Aplicacao.status == status)
    return db.scalars(consulta.order_by(Aplicacao.data_aplicacao.desc(), Aplicacao.criado_em.desc())).all()
