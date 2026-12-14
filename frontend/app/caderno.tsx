"use client";

import { useState, type FormEvent, type ReactNode } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import BulaProduto from "./bula-produto";
import EstoqueSaldos from "./estoque-saldos";
import { enviar } from "../lib/api";
import { diaAtual, formatarData, selecionarFazenda, usarConsulta } from "../lib/consultas";
import type { Aplicacao, Carencia, Estoque, Fazenda, Ocorrencia, Produto, Resumo, Talhao, Validacao } from "../lib/contratos";

const titulos = { geral: "Visão geral", aplicacoes: "Aplicações", estoque: "Estoque", ocorrencias: "Ocorrências" };
const culturas = ["café", "milho", "soja", "cana-de-açúcar", "algodão", "feijão", "arroz irrigado", "trigo", "girassol"];

export function Formulario({ id, titulo, children, salvar, acao = "Salvar", bloqueado = false }: {
  id?: string; titulo: string; children: ReactNode; salvar: (dados: Record<string, string>) => Promise<unknown>;
  acao?: string; bloqueado?: boolean;
}) {
  const mutacao = useMutation({ mutationFn: salvar });
  function enviarForm(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    if (bloqueado || mutacao.isPending) return;
    const form = evento.currentTarget;
    mutacao.mutate(Object.fromEntries(new FormData(form)) as Record<string, string>, {
      onSuccess: () => form.reset(),
    });
  }
  return <form id={id} className="painel formulario" onSubmit={enviarForm} aria-busy={mutacao.isPending}>
    <h2>{titulo}</h2>{children}
    {mutacao.error && <p role="alert" className="erro">{mutacao.error.message}</p>}
    {mutacao.isSuccess && <p role="status">Registro salvo.</p>}
    <button disabled={bloqueado || mutacao.isPending}>{mutacao.isPending ? "Salvando…" : acao}</button>
  </form>;
}

export function SelecaoFazenda({ fazendas, valor, mudar }: { fazendas: Fazenda[]; valor: string; mudar: (id: string) => void }) {
  return <label>Fazenda<select value={valor} onChange={(evento) => mudar(evento.target.value)}>
    {fazendas.map((item) => <option value={item.id} key={item.id}>{item.nome}</option>)}
  </select></label>;
}

export function PainelCarencia({ itens }: { itens: Carencia[] }) {
  const textos = { sem_aplicacoes: "Sem aplicações para calcular carência", indeterminada: "Carência indeterminada", em_carencia: "Em carência", encerrada: "Carência encerrada" };
  return <section className="painel"><h2>Carência por talhão</h2>
    {itens.length === 0 && <p className="estado-vazio">Nenhum talhão cadastrado.</p>}
    <ul className="lista">{itens.map((item) => <li key={item.talhao_id}><strong>{item.nome}</strong>
      <span className="status" data-status={item.situacao}>{textos[item.situacao]}{item.data_fim && (item.situacao === "em_carencia" ? " até " : " em ") + formatarData(item.data_fim)}</span></li>)}</ul>
  </section>;
}

export function PainelResumo({ resumo, fazendaId }: { resumo: Resumo | undefined; fazendaId?: string }) {
  if (!resumo) return null;
  const pendencias = resumo.pendencias_por_fazenda.filter((item) => !fazendaId || item.fazenda_id === fazendaId);
  const estoque = resumo.estoque_baixo.filter((item) => !fazendaId || item.fazenda_id === fazendaId);
  return <div className="dois">
    <section className="painel"><h2>{fazendaId ? "Pendências da fazenda" : "Pendências por fazenda"}</h2>
      {pendencias.length ? <ul className="lista">{pendencias.map((item) =>
        <li key={item.fazenda_id}><strong>{item.nome}</strong><span>{item.quantidade}</span></li>)}</ul> : <p className="estado-vazio">Nenhuma pendência.</p>}</section>
    <section className="painel"><h2>Estoque baixo</h2>
      {estoque.length ? <ul className="lista">{estoque.map((item) =>
        <li key={item.fazenda_id + item.produto_id}><span>{item.nome_comercial}{!fazendaId && item.fazenda_nome && " · " + item.fazenda_nome}</span><strong>{item.quantidade} {item.unidade}</strong></li>)}</ul> : <p className="estado-vazio">Sem alertas de estoque.</p>}</section>
  </div>;
}

function EscolherTalhao({ itens, valor, mudar }: { itens: Talhao[]; valor?: string; mudar?: (id: string) => void }) {
  return <label>Talhão<select name="talhao_id" required value={valor} onChange={mudar ? (e) => mudar(e.target.value) : undefined}>
    <option value="">Selecione</option>{itens.map((t) => <option key={t.id} value={t.id}>{t.nome} · {t.cultura}</option>)}
  </select></label>;
}

function EscolherProduto({ itens, valor, mudar, cultura }: {
  itens: Produto[]; valor?: string; mudar?: (id: string) => void; cultura?: string;
}) {
  const [busca, buscar] = useState("");
  const [selecionado, selecionar] = useState("");
  const termo = busca.trim().toLocaleLowerCase("pt-BR");
  const pesquisa = usarConsulta<Produto[]>(["produtos", cultura ?? "", termo],
    `/produtos?busca=${encodeURIComponent(termo)}&cultura=${encodeURIComponent(cultura ?? "")}`, Boolean(cultura && termo));
  const encontrados = itens.filter((p) => p.id === (valor ?? selecionado) || (cultura && termo
    ? pesquisa.data?.some((resultado) => resultado.id === p.id)
    : [p.nome_comercial, p.ingrediente_ativo].some((texto) => texto.toLocaleLowerCase("pt-BR").includes(termo))));
  return <>
    <label>{cultura ? "Buscar por produto, ingrediente ou alvo" : "Buscar por nome ou ingrediente"}
      <input type="search" value={busca} onChange={(e) => buscar(e.target.value)} /></label>
    {cultura && termo && pesquisa.isFetching && <p role="status">Buscando produtos…</p>}
    {cultura && termo && pesquisa.error && <p role="alert" className="erro">{pesquisa.error.message}</p>}
    {cultura && termo && pesquisa.data?.length === 0 && <p className="estado-vazio">Nenhum produto encontrado para {cultura}.</p>}
    <label>Produto<select name="produto_id" required value={valor}
      onChange={(e) => { selecionar(e.target.value); mudar?.(e.target.value); }}>
      <option value="">Selecione</option>{encontrados.map((p) => <option key={p.id} value={p.id}>{p.nome_comercial} ({p.unidade})</option>)}
    </select></label>
  </>;
}

function FormAplicacao({ fazendaId, talhoes, produtos, salvar }: { fazendaId: string; talhoes: Talhao[]; produtos: Produto[]; salvar: (dados: unknown) => Promise<unknown> }) {
  const [talhao, mudarTalhao] = useState("");
  const [produto, mudarProduto] = useState("");
  const [praga, mudarPraga] = useState("");
  const [dose, mudarDose] = useState("");
  const [dia, mudarDia] = useState(diaAtual);
  const dados = { talhao_id: talhao, produto_id: produto, praga_alvo: praga || null, dose_ha: dose, data_aplicacao: dia };
  const previa = useQueryPrevia(fazendaId, dados, Boolean(talhao && produto && Number(dose) > 0 && dia && dia >= diaAtual()));
  const produtoSelecionado = produtos.find((item) => item.id === produto);
  const cultura = talhoes.find((item) => item.id === talhao)?.cultura;
  const unidade = produtoSelecionado?.unidade;
  return <Formulario id="nova-aplicacao" titulo="Planejar aplicação" acao="Enviar para revisão"
    bloqueado={!previa.data || previa.isFetching || previa.isError}
    salvar={async (form) => {
      await salvar({ ...dados, observacao: form.observacao || null });
      mudarPraga("");
      mudarDose("");
    }}>
    <EscolherTalhao itens={talhoes} valor={talhao} mudar={mudarTalhao} />
    <EscolherProduto itens={produtos} valor={produto} mudar={mudarProduto} cultura={cultura} />
    {produtoSelecionado && cultura && <BulaProduto key={produtoSelecionado.id} produto={produtoSelecionado} cultura={cultura} />}
    <label>Praga ou doença alvo<input value={praga} onChange={(e) => mudarPraga(e.target.value)} /></label>
    <label>Dose proposta por hectare{unidade && " (" + unidade + "/ha)"}<input type="number" min="0.001" step="0.001" required value={dose} onChange={(e) => mudarDose(e.target.value)} /></label>
    <label>Data prevista<input type="date" value={dia} onChange={(e) => mudarDia(e.target.value)} min={diaAtual()} required /></label>
    <label>Observação<textarea name="observacao" /></label>
    <div aria-live="polite">{previa.isFetching && <p>Conferindo aplicação…</p>}
      {previa.data && <div className="previa"><strong>{previa.data.aprovada ? "Pronto para enviar ao agrônomo" : "Pontos para revisão do agrônomo"}</strong>
        <ul>{previa.data.motivos_pendencia.map((motivo) => <li key={motivo}>{motivo}</li>)}</ul></div>}
      {previa.error && <p role="alert" className="erro">{previa.error.message}</p>}</div>
  </Formulario>;
}

function useQueryPrevia(fazendaId: string, dados: Record<string, string | null>, habilitada: boolean) {
  return useQuery({ queryKey: ["previa", fazendaId, dados], enabled: habilitada,
    queryFn: () => enviar<Validacao>("/aplicacoes/validar", dados), staleTime: 0 });
}

export function Registro({ item, produtos, talhoes, recolhivel = false, children }: {
  item: Aplicacao; produtos: Produto[]; talhoes: Talhao[]; recolhivel?: boolean; children?: ReactNode;
}) {
  const produto = produtos.find((p) => p.id === item.produto_id);
  const talhao = talhoes.find((t) => t.id === item.talhao_id);
  const status = item.status === "recusada" ? "Recusada" : item.executada_em
    ? (item.status === "pendente" ? "Executada · revisão pendente" : "Executada") :
    item.status === "aprovada" ? "Autorizada" : "Aguardando revisão";
  const titulo = <span className="registro-titulo">
    <strong>{produto?.nome_comercial ?? "Aplicação"}</strong><span className="status" data-status={item.status}>{status}</span>
  </span>;
  const local = talhao ? `${talhao.nome} · ${talhao.cultura}` : "Talhão";
  const origem = item.origem === "manual" ? "Manual" : "Agente";
  const detalhes = <>
    <p className="registro-dados">{recolhivel ? `Origem ${origem.toLowerCase()}` : `${local} · ${origem}`}</p>
    {item.planejada && <p className="registro-dados">Prevista para <time dateTime={item.data_aplicacao}>{formatarData(item.data_aplicacao)}</time></p>}
    {item.executada_em && <p className="registro-dados">Executada em <time dateTime={item.executada_em}>{formatarData(item.executada_em)}</time></p>}
    <p className="registro-dados">{item.praga_alvo ?? "Praga não informada"} · {item.dose_ha} {produto?.unidade ?? ""}/ha</p>
    {item.motivos_pendencia.length > 0 && <div className="registro-motivos"><strong>Motivos da pendência</strong><ul>{item.motivos_pendencia.map((m) => <li key={m}>{m}</li>)}</ul></div>}
    {item.motivo_recusa && <p>Motivo da recusa: {item.motivo_recusa}</p>}
    {produto && talhao && !produto.exemplo && <BulaProduto produto={produto} cultura={talhao.cultura} />}
    {item.observacao && <p>{item.observacao}</p>}{children}
  </>;
  if (!recolhivel) return <article className="registro">{titulo}{detalhes}</article>;
  const dataResumo = item.executada_em ?? item.data_aplicacao;
  return <details className="registro registro-recolhivel">
    <summary><span>{titulo}<span className="registro-local">{local} · <time dateTime={dataResumo}>{formatarData(dataResumo)}</time></span></span></summary>
    <div className="registro-detalhes">{detalhes}</div>
  </details>;
}

function ConfirmarExecucao({ item, salvar }: { item: Aplicacao; salvar: (dados: Record<string, string>) => Promise<void> }) {
  if (item.data_aplicacao > diaAtual()) return null;
  return <details className="bula-produto">
    <summary>Registrar execução</summary>
    <Formulario titulo="Confirmar aplicação realizada" acao="Confirmar execução" salvar={salvar}>
      <label>Data efetiva<input name="executada_em" type="date" min={item.data_aplicacao} max={diaAtual()}
        defaultValue={diaAtual()} required /></label>
    </Formulario>
  </details>;
}

export function DadosFazenda({ id, area, somenteLeitura = false }: { id: string; area: keyof typeof titulos; somenteLeitura?: boolean }) {
  const cliente = useQueryClient();
  const base = "/fazendas/" + id;
  const talhoes = usarConsulta<Talhao[]>(["talhoes", id], base + "/talhoes");
  const produtos = usarConsulta<Produto[]>(["produtos"], "/produtos", area !== "geral" || somenteLeitura);
  const aplicacoes = usarConsulta<Aplicacao[]>(["aplicacoes", id], base + "/aplicacoes", area === "aplicacoes" || somenteLeitura);
  const estoque = usarConsulta<Estoque[]>(["estoque", id], base + "/estoque", area === "estoque" || somenteLeitura);
  const ocorrencias = usarConsulta<Ocorrencia[]>(["ocorrencias", id], base + "/ocorrencias", area === "ocorrencias" || somenteLeitura);
  const carencia = usarConsulta<Carencia[]>(["carencia", id], "/dashboard/carencia?fazenda_id=" + id, area === "geral");
  const erro = talhoes.error ?? produtos.error ?? aplicacoes.error ?? estoque.error ?? ocorrencias.error ?? carencia.error;

  async function salvar(caminho: string, dados: unknown, chaves: string[]) {
    await enviar(caminho, dados);
    await Promise.all(chaves.map((chave) => cliente.invalidateQueries({ queryKey: [chave] })));
  }

  const campos = talhoes.data ?? [];
  const catalogo = produtos.data ?? [];
  if (erro) return <p role="alert" className="erro">{erro.message}</p>;

  return <>
    {area === "geral" && <div className="dois">
      {carencia.data && <PainelCarencia itens={carencia.data} />}
      {!somenteLeitura && <Formulario titulo="Cadastrar talhão" salvar={(d) => salvar(base + "/talhoes", d, ["talhoes", "carencia"])}>
        <label>Nome<input name="nome" required /></label><label>Área (ha)<input name="area_ha" type="number" step="0.01" min="0.01" required /></label>
        <label>Cultura<select name="cultura" required defaultValue=""><option value="">Selecione</option>
          {culturas.map((cultura) => <option key={cultura} value={cultura}>{cultura}</option>)}</select></label>
        <label>Variedade<input name="variedade" /></label>
      </Formulario>}
    </div>}
    {(area === "aplicacoes" || somenteLeitura) && <div className="dois">
      {!somenteLeitura && <FormAplicacao fazendaId={id} talhoes={campos} produtos={catalogo}
        salvar={(d) => salvar("/aplicacoes", d, ["aplicacoes", "estoque", "carencia", "resumo", "previa"])} />}
      <section className="painel"><h2>Histórico de aplicações</h2>
        {aplicacoes.data?.length === 0 && <p className="estado-vazio">Nenhuma aplicação registrada.</p>}
        {aplicacoes.data?.map((item) => <Registro key={item.id} item={item} produtos={catalogo} talhoes={campos} recolhivel>
          {!somenteLeitura && item.planejada && item.status === "aprovada" && !item.executada_em &&
            <ConfirmarExecucao item={item} salvar={(d) => salvar(`/aplicacoes/${item.id}/confirmar-execucao`, d,
              ["aplicacoes", "estoque", "carencia", "resumo", "previa"])} />}
        </Registro>)}</section>
    </div>}
    {(area === "estoque" || somenteLeitura) && <div className="dois">
      {!somenteLeitura && <Formulario titulo="Entrada de estoque" salvar={(d) => salvar(base + "/estoque/entradas", d, ["estoque", "resumo", "previa"])}>
        <EscolherProduto itens={catalogo} /><label>Quantidade na unidade do produto<input name="quantidade" type="number" min="0.001" step="0.001" required /></label>
      </Formulario>}
      <EstoqueSaldos itens={estoque.data} somenteLeitura={somenteLeitura} />
    </div>}
    {(area === "ocorrencias" || somenteLeitura) && <div className="dois">
      {!somenteLeitura && <Formulario titulo="Registrar ocorrência" salvar={(d) => salvar(base + "/ocorrencias", d, ["ocorrencias"])}>
        <EscolherTalhao itens={campos} /><label>Praga<input name="praga" required /></label>
        <label>Severidade<select name="severidade"><option value="baixa">Baixa</option><option value="media">Média</option><option value="alta">Alta</option></select></label>
        <label>Data da observação<input name="observada_em" type="date" defaultValue={diaAtual()} max={diaAtual()} required /></label>
        <label>Observação<textarea name="observacao" /></label>
      </Formulario>}
      <section className="painel"><h2>Ocorrências registradas</h2>
        {ocorrencias.data?.length === 0 && <p className="estado-vazio">Nenhuma ocorrência registrada.</p>}
        {ocorrencias.data?.map((item) => <article className="registro" key={item.id}><strong>{item.praga}</strong>
          <p>{campos.find((t) => t.id === item.talhao_id)?.nome} · {formatarData(item.observada_em)} · {item.severidade}</p>
          {item.observacao && <p>{item.observacao}</p>}</article>)}</section>
    </div>}
  </>;
}

export default function Caderno({ area, fazendaInicial }: { area: keyof typeof titulos; fazendaInicial?: string }) {
  const fazendas = usarConsulta<Fazenda[]>(["fazendas"], "/fazendas");
  const resumo = usarConsulta<Resumo>(["resumo"], "/dashboard/resumo", area === "geral");
  const [escolhida, mudar] = useState("");
  const escolha = selecionarFazenda(fazendas.data ?? [], escolhida, fazendaInicial);
  const fazenda = fazendas.data?.find((item) => item.id === escolha);
  return <><header className="cabecalho"><h1>{titulos[area]}</h1>
    {escolha && <SelecaoFazenda fazendas={fazendas.data ?? []} valor={escolha} mudar={mudar} />}</header>
    {fazendas.error && <p role="alert" className="erro">{fazendas.error.message}</p>}
    {fazendas.data?.length === 0 && <p className="estado-vazio">Nenhuma fazenda vinculada.</p>}
    {area === "geral" && fazenda && <section className="painel-acao">
      <div><h2>{fazenda.nome}</h2><p>{fazenda.municipio} · {fazenda.uf}</p></div>
      <Link className="botao" href={`/produtor/aplicacoes?fazenda=${encodeURIComponent(fazenda.id)}#nova-aplicacao`}>
        Planejar aplicação <span aria-hidden="true">↗</span>
      </Link>
    </section>}
    {escolha && <DadosFazenda key={escolha} id={escolha} area={area} />}
    {area === "geral" && escolha && <PainelResumo resumo={resumo.data} fazendaId={escolha} />}
    {area === "geral" && resumo.error && <p role="alert" className="erro">{resumo.error.message}</p>}
  </>;
}

export function LinkFazenda({ fazenda }: { fazenda: Fazenda }) {
  return <Link href={"/agronomo/fazendas/" + fazenda.id}>{fazenda.nome}</Link>;
}
