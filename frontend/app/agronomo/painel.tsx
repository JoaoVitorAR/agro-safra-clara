"use client";

import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { DadosFazenda, Formulario, LinkFazenda, PainelCarencia, PainelResumo, Registro, SelecaoFazenda } from "../caderno";
import { enviar } from "../../lib/api";
import { selecionarFazenda, usarConsulta } from "../../lib/consultas";
import type { Aplicacao, Carencia, Fazenda, Interesse, Produto, Resumo, Talhao, Usuario } from "../../lib/contratos";

function Seletor({ escolhido, mudar, fazendas }: { escolhido: string; mudar: (id: string) => void; fazendas: Fazenda[] }) {
  if (!fazendas.length) return <p>Nenhuma fazenda vinculada.</p>;
  return <SelecaoFazenda fazendas={fazendas} valor={escolhido} mudar={mudar} />;
}

export function Painel() {
  const fazendas = usarConsulta<Fazenda[]>(["fazendas"], "/fazendas");
  const resumo = usarConsulta<Resumo>(["resumo"], "/dashboard/resumo");
  const interesses = usarConsulta<Interesse[]>(["interesses"], "/interesses");
  const novos = interesses.data?.filter((item) => item.status === "novo").length;
  const [escolhida, mudar] = useState("");
  const lista = fazendas.data ?? [];
  const id = selecionarFazenda(lista, escolhida) ?? "";
  const fazenda = lista.find((item) => item.id === id);
  const quantidade = resumo.data?.pendencias_por_fazenda.find((item) => item.fazenda_id === id)?.quantidade ?? 0;
  const carencia = usarConsulta<Carencia[]>(["carencia", id], "/dashboard/carencia?fazenda_id=" + id, Boolean(id));
  return <><header className="cabecalho"><h1>Visão agronômica</h1>{fazendas.data && <Seletor escolhido={id} mudar={mudar} fazendas={lista} />}</header>
    {(fazendas.error ?? resumo.error ?? carencia.error) && <p role="alert" className="erro">{(fazendas.error ?? resumo.error ?? carencia.error)?.message}</p>}
    {fazenda && <section className="painel-acao">
      <div><h2>{fazenda.nome}</h2>{resumo.data && <p>{quantidade} {quantidade === 1 ? "aplicação pendente" : "aplicações pendentes"}</p>}</div>
      <Link className="botao" href={`/agronomo/aprovacoes?fazenda=${encodeURIComponent(fazenda.id)}`}>
        Revisar pendências <span aria-hidden="true">↗</span>
      </Link>
    </section>}
    <div className="dois">{carencia.data && <PainelCarencia itens={carencia.data} />}
      <section className="painel"><h2>Interessados</h2>
        {novos !== undefined && <p>{novos} {novos === 1 ? "novo pedido" : "novos pedidos"}</p>}
        {interesses.error && <p role="alert" className="erro">Não foi possível carregar os pedidos.</p>}
        <Link href="/agronomo/interesses">Ver fila de interessados</Link>
      </section>
      <section className="painel"><h2>Aplicações por origem neste mês</h2>
        <ul className="lista"><li><span>Manual</span><strong>{resumo.data?.aplicacoes_por_origem.manual ?? 0}</strong></li>
          <li><span>Agente</span><strong>{resumo.data?.aplicacoes_por_origem.agente ?? 0}</strong></li></ul></section>
      <section className="painel"><h2>Fazendas atendidas</h2><ul className="lista">{lista.map((item) =>
        <li key={item.id}><LinkFazenda fazenda={item} /><span>{item.municipio} · {item.uf}</span></li>)}</ul></section>
    </div>
    <PainelResumo resumo={resumo.data} />
  </>;
}

function Decisao({ item, id, produto, confirmar }: {
  item: Aplicacao; id: string; produto: Produto | undefined; confirmar: (item: Aplicacao) => void;
}) {
  const [motivo, editarMotivo] = useState("");
  const [recusando, mostrarRecusa] = useState(false);
  const [conferiuBula, marcarConferencia] = useState(false);
  const exigeConferencia = item.planejada && produto && !produto.exemplo;
  const cliente = useQueryClient();
  const decisao = useMutation({
    mutationFn: ({ acao, texto }: { acao: string; texto?: string }) =>
      enviar<Aplicacao>("/aplicacoes/" + item.id + "/" + acao,
        acao === "aprovar" ? { conferiu_bula: conferiuBula } : { motivo: texto }),
    onSuccess: async (aplicacao) => {
      confirmar(aplicacao);
      await Promise.all(["fila", "aplicacoes", "estoque", "carencia", "resumo"].map((chave) =>
        cliente.invalidateQueries({ queryKey: chave === "resumo" ? [chave] : [chave, id] })));
    },
  });
  return <div className="decisao">
    {exigeConferencia && <label className="conferir-bula">
      <input type="checkbox" checked={conferiuBula} onChange={(e) => marcarConferencia(e.target.checked)} />
      Conferi a bula completa e o receituário agronômico para este planejamento.
    </label>}
    <div className="acoes"><button disabled={decisao.isPending || !produto || Boolean(exigeConferencia && !conferiuBula)}
      onClick={() => decisao.mutate({ acao: "aprovar" })}>{item.planejada ? "Aprovar planejamento" : "Aprovar registro"}</button>
      <button className="secundario" disabled={decisao.isPending} onClick={() => mostrarRecusa(!recusando)}>{recusando ? "Cancelar recusa" : "Recusar"}</button></div>
    {recusando && <form className="formulario" onSubmit={(e) => {
      e.preventDefault();
      if (motivo.trim()) decisao.mutate({ acao: "recusar", texto: motivo.trim() });
    }}><label>Motivo da recusa<textarea required value={motivo} onChange={(e) => editarMotivo(e.target.value)} /></label>
      <button disabled={decisao.isPending || !motivo.trim()}>Confirmar recusa</button></form>}
    {decisao.error && <p role="alert" className="erro">{decisao.error.message}</p>}
  </div>;
}

export function Aprovacoes({ fazendaInicial }: { fazendaInicial?: string }) {
  const fazendas = usarConsulta<Fazenda[]>(["fazendas"], "/fazendas");
  const [escolhida, mudar] = useState("");
  const [confirmacao, definirConfirmacao] = useState<{ fazendaId: string; aplicacao: Aplicacao }>();
  const lista = fazendas.data ?? [];
  const id = selecionarFazenda(lista, escolhida, fazendaInicial) ?? "";
  const fila = usarConsulta<Aplicacao[]>(["fila", id], "/fazendas/" + id + "/aplicacoes?status=pendente", Boolean(id));
  const talhoes = usarConsulta<Talhao[]>(["talhoes", id], "/fazendas/" + id + "/talhoes", Boolean(id));
  const produtos = usarConsulta<Produto[]>(["produtos"], "/produtos", Boolean(id));
  const erro = fazendas.error ?? fila.error ?? talhoes.error ?? produtos.error;
  const revisada = confirmacao?.fazendaId === id ? confirmacao.aplicacao : undefined;
  const pendentes = fila.data?.filter((item) => item.id !== revisada?.id);
  return <><header className="cabecalho"><h1>Aprovações</h1>{fazendas.data && <Seletor escolhido={id} mudar={mudar} fazendas={lista} />}</header>
    {erro && <p role="alert" className="erro">{erro.message}</p>}
    {id && <section className="painel"><h2>Pendências de {lista.find((f) => f.id === id)?.nome}</h2>
      {revisada && <Registro item={revisada} produtos={produtos.data ?? []} talhoes={talhoes.data ?? []}>
        <p role="status" className="confirmacao">{revisada.status === "recusada" ? "Recusa registrada." : revisada.planejada ? "Planejamento autorizado." : "Registro aprovado."}</p>
      </Registro>}
      {pendentes?.length === 0 && <p className="estado-vazio">Nenhuma aplicação pendente.</p>}
      {pendentes?.map((item) => <Registro key={item.id} item={item} produtos={produtos.data ?? []} talhoes={talhoes.data ?? []}>
        <Decisao item={item} id={id} produto={produtos.data?.find((produto) => produto.id === item.produto_id)}
          confirmar={(aplicacao) => definirConfirmacao({ fazendaId: id, aplicacao })} />
      </Registro>)}</section>}</>;
}

export function Produtores() {
  const cliente = useQueryClient();
  const produtores = usarConsulta<Usuario[]>(["produtores"], "/usuarios");
  const fazendas = usarConsulta<Fazenda[]>(["fazendas"], "/fazendas");
  const erro = produtores.error ?? fazendas.error;
  async function salvar(rota: string, dados: Record<string, string>, chave: string) {
    await enviar(rota, dados);
    await cliente.invalidateQueries({ queryKey: [chave] });
  }
  return <><header className="cabecalho"><h1>Produtores e fazendas</h1></header>
    {erro && <p role="alert" className="erro">{erro.message}</p>}
    <div className="dois">
      <Formulario titulo="Cadastrar produtor" salvar={(d) => salvar("/usuarios", d, "produtores")}>
        <label>Nome<input name="nome" required /></label><label>E-mail<input name="email" type="email" required /></label>
        <label>Senha inicial<input name="senha" type="password" minLength={8} autoComplete="new-password" required /></label>
      </Formulario>
      <Formulario titulo="Cadastrar fazenda" salvar={(d) => salvar("/fazendas", d, "fazendas")}>
        <label>Produtor<select name="produtor_id" required><option value="">Selecione</option>
          {produtores.data?.map((p) => <option value={p.id} key={p.id}>{p.nome}</option>)}</select></label>
        <label>Nome da fazenda<input name="nome" required /></label><label>Município<input name="municipio" required /></label>
        <label>UF<input name="uf" maxLength={2} pattern="[A-Z]{2}" placeholder="MG" required /></label>
      </Formulario>
      <section className="painel"><h2>Produtores</h2><ul className="lista">{produtores.data?.map((item) =>
        <li key={item.id}><strong>{item.nome}</strong><span>{item.email}</span></li>)}</ul></section>
      <section className="painel"><h2>Fazendas</h2><ul className="lista">{fazendas.data?.map((item) =>
        <li key={item.id}><LinkFazenda fazenda={item} /><span>{item.municipio} · {item.uf}</span></li>)}</ul></section>
    </div></>;
}

export function FazendaDetalhe({ id }: { id: string }) {
  const fazendas = usarConsulta<Fazenda[]>(["fazendas"], "/fazendas");
  const fazenda = fazendas.data?.find((item) => item.id === id);
  if (fazendas.isPending) return <p>Carregando fazenda…</p>;
  if (fazendas.error) return <p role="alert" className="erro">{fazendas.error.message}</p>;
  if (!fazenda) return <p role="alert">Fazenda não encontrada.</p>;
  return <><header className="cabecalho"><div><h1>{fazenda.nome}</h1><p>{fazenda.municipio} · {fazenda.uf}</p></div></header>
    <DadosFazenda id={id} area="geral" somenteLeitura /></>;
}
