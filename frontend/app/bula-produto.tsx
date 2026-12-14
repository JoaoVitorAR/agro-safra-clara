"use client";

import { useState } from "react";
import { usarConsulta } from "../lib/consultas";
import type { Produto, RegraBula } from "../lib/contratos";

export default function BulaProduto({ produto, cultura }: { produto: Produto; cultura: string }) {
  const [aberta, abrir] = useState(false);
  const consulta = usarConsulta<RegraBula[]>(["regras", produto.id], `/produtos/${produto.id}/regras`, aberta);
  const regras = consulta.data?.filter((regra) => regra.cultura === cultura);
  return <details className="bula-produto" onToggle={(evento) => abrir(evento.currentTarget.open)}>
    <summary>{produto.exemplo ? "Consultar dados fictícios" : "Consultar referência de bula"}</summary>
    <p>{produto.ingrediente_ativo}{produto.registro_mapa && ` · Registro MAPA ${produto.registro_mapa}`}</p>
    {aberta && consulta.isPending && <p role="status">Carregando alvos para {cultura}…</p>}
    {consulta.error && <p role="alert" className="erro">{consulta.error.message}</p>}
    {regras?.length === 0 && <p>O catálogo ainda não tem referência para este produto em {cultura}.</p>}
    {regras?.map((regra) => <div className="bula-alvo" key={regra.id}>
      <strong>{regra.praga}</strong>{regra.alvo_cientifico && <p><i>{regra.alvo_cientifico}</i></p>}
      {regra.dose_bula && <p>Dose descrita na bula · {regra.dose_bula}</p>}
      {regra.limite_bula && <p>{regra.limite_bula}</p>}
      <p>{produto.exemplo ? "Carência fictícia" : "Intervalo de segurança na bula"} · {regra.carencia_dias} dias</p>
      {regra.fonte_url && <a href={`${regra.fonte_url}#page=${regra.pagina_bula ?? 1}`} target="_blank" rel="noreferrer">
        Abrir bula{regra.pagina_bula ? ` · pág. ${regra.pagina_bula}` : ""}
      </a>}
    </div>)}
    {!produto.exemplo && <p>Confira a bula completa e o receituário com o agrônomo responsável.</p>}
  </details>;
}
