"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { enviar } from "../../../lib/api";
import { usarConsulta } from "../../../lib/consultas";
import type { Interesse } from "../../../lib/contratos";

const formatoData = new Intl.DateTimeFormat("pt-BR", {
  dateStyle: "short", timeStyle: "short", timeZone: "America/Sao_Paulo",
});

function Pedido({ item }: { item: Interesse }) {
  const cliente = useQueryClient();
  const contato = useMutation({
    mutationFn: () => enviar<Interesse>(`/interesses/${item.id}/contatar`),
    onSuccess: () => cliente.invalidateQueries({ queryKey: ["interesses"] }),
  });
  const whatsapp = `+55 (${item.whatsapp.slice(2, 4)}) ${item.whatsapp.slice(4, -4)}-${item.whatsapp.slice(-4)}`;

  return <li className="registro">
    <div className="registro-titulo"><strong>{item.nome}</strong>
      <span className="status" data-status={item.status}>{item.status === "novo" ? "Novo" : "Contatado"}</span>
    </div>
    <p className="registro-dados">WhatsApp {whatsapp}</p>
    <p className="registro-dados">{item.municipio && item.uf ? `${item.municipio} · ${item.uf}` : "Localização não informada"}</p>
    <p className="registro-dados">Recebido em <time dateTime={item.criado_em}>{formatoData.format(new Date(item.criado_em))}</time></p>
    {item.contatado_em && <p className="registro-dados">Contatado em <time dateTime={item.contatado_em}>{formatoData.format(new Date(item.contatado_em))}</time></p>}
    <div className="acoes decisao">
      <a className="botao secundario" href={`https://wa.me/${item.whatsapp}`} target="_blank" rel="noreferrer">Abrir WhatsApp</a>
      {item.status === "novo" && <button type="button" disabled={contato.isPending} onClick={() => contato.mutate()}>
        {contato.isPending ? "Registrando…" : "Marcar como contatado"}
      </button>}
    </div>
    {contato.error && <p role="alert" className="erro">{contato.error.message}</p>}
    <p role="status">{contato.isSuccess ? "Contato registrado." : null}</p>
  </li>;
}

export default function Interesses() {
  const fila = usarConsulta<Interesse[]>(["interesses"], "/interesses");
  return <>
    <header className="cabecalho"><h1>Interessados</h1></header>
    <section className="painel" aria-label="Pedidos de interesse">
      {fila.isPending && <p role="status">Carregando pedidos…</p>}
      {fila.error && <p role="alert" className="erro">{fila.error.message}</p>}
      {fila.data?.length === 0 && <p className="estado-vazio">Nenhum pedido de interesse recebido.</p>}
      {fila.data && fila.data.length > 0 && <>
        <p>Converse com o produtor pelo WhatsApp e registre o contato depois.</p>
        <ul className="decisao" role="list">{fila.data.map((item) => <Pedido key={item.id} item={item} />)}</ul>
      </>}
    </section>
  </>;
}
