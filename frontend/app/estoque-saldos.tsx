"use client";

import { useState, type FormEvent } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../lib/api";
import type { Estoque } from "../lib/contratos";

type Movimento = { tipo: "ajustar"; quantidade: string } | { tipo: "remover" };

function SaldoProduto({ item, somenteLeitura, notificar }: {
  item: Estoque; somenteLeitura: boolean; notificar: (mensagem: string) => void;
}) {
  const [acao, escolher] = useState<Movimento["tipo"] | null>(null);
  const cliente = useQueryClient();
  const rota = `/fazendas/${item.fazenda_id}/estoque/${item.produto_id}`;
  const movimento = useMutation({
    mutationFn: (dados: Movimento) => api<void>(rota, dados.tipo === "remover" ? { method: "DELETE" } : {
      method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ quantidade: dados.quantidade }),
    }),
    onSuccess: async (_, dados) => {
      await Promise.all([
        cliente.invalidateQueries({ queryKey: ["estoque", item.fazenda_id] }),
        cliente.invalidateQueries({ queryKey: ["resumo"] }),
        cliente.invalidateQueries({ queryKey: ["previa", item.fazenda_id] }),
      ]);
      escolher(null);
      notificar(dados.tipo === "remover" ? "Produto removido do estoque." : "Quantidade atualizada.");
    },
  });

  function editar(tipo: Movimento["tipo"] | null) {
    movimento.reset();
    escolher(tipo);
    notificar("");
  }

  function ajustar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    if (movimento.isPending) return;
    const dados = new FormData(evento.currentTarget);
    movimento.mutate({ tipo: "ajustar", quantidade: String(dados.get("quantidade")) });
  }

  return <li className="estoque-item">
    <div className="estoque-saldo"><span>{item.nome_comercial}</span><strong>{item.quantidade} {item.unidade}</strong></div>
    {!somenteLeitura && !acao && <div className="acoes estoque-acoes">
      <button type="button" className="secundario" aria-label={`Alterar quantidade de ${item.nome_comercial}`} onClick={() => editar("ajustar")}>
        Alterar quantidade
      </button>
      <button type="button" className="secundario estoque-excluir" aria-label={`Excluir ${item.nome_comercial} do estoque`} onClick={() => editar("remover")}>
        Excluir
      </button>
    </div>}
    {acao === "ajustar" && <form className="formulario" method="post" onSubmit={ajustar}>
      <label>Nova quantidade ({item.unidade})<input name="quantidade" type="number" min="0" max="999999999.999" step="0.001"
        defaultValue={item.quantidade} required disabled={movimento.isPending} autoFocus /></label>
      <div className="acoes estoque-acoes">
        <button disabled={movimento.isPending}>Salvar quantidade</button>
        <button type="button" className="secundario" disabled={movimento.isPending} onClick={() => editar(null)}>Cancelar</button>
      </div>
    </form>}
    {acao === "remover" && <div className="formulario">
      <p>Excluir o saldo de {item.nome_comercial} desta fazenda?</p>
      <div className="acoes estoque-acoes">
        <button type="button" className="estoque-confirmar-exclusao" disabled={movimento.isPending}
          onClick={() => movimento.mutate({ tipo: "remover" })}>Confirmar exclusão</button>
        <button type="button" className="secundario" disabled={movimento.isPending} onClick={() => editar(null)} autoFocus>Cancelar</button>
      </div>
    </div>}
    {movimento.error && <p role="alert" className="erro">{movimento.error.message}</p>}
  </li>;
}

export default function EstoqueSaldos({ itens, somenteLeitura }: { itens: Estoque[] | undefined; somenteLeitura: boolean }) {
  const [mensagem, notificar] = useState("");
  return <section className="painel"><h2>Saldo por produto</h2>
    <p role="status" className="confirmacao">{mensagem}</p>
    {itens?.length === 0 && <p className="estado-vazio">Nenhuma entrada cadastrada.</p>}
    <ul className="lista">{itens?.map((item) => <SaldoProduto key={item.produto_id}
      item={item} somenteLeitura={somenteLeitura} notificar={notificar} />)}</ul>
  </section>;
}
