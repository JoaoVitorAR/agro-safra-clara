"use client";

import type { FormEvent } from "react";
import { useMutation } from "@tanstack/react-query";
import { enviar, ErroApi } from "../lib/api";

const estados = ["AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA",
  "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO"].sort();

export default function InteresseForm() {
  const pedido = useMutation({
    mutationFn: (dados: { nome: string; whatsapp: string; municipio: string; uf: string }) => enviar("/interesses", dados),
  });

  function enviarFormulario(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    if (pedido.isPending) return;
    const formulario = evento.currentTarget;
    const campos = new FormData(formulario);
    pedido.mutate({
      nome: String(campos.get("nome")), whatsapp: String(campos.get("whatsapp")),
      municipio: String(campos.get("municipio")), uf: String(campos.get("uf")),
    }, {
      onSuccess: () => formulario.reset(),
    });
  }

  return <form className="formulario interesse-form" method="post" onSubmit={enviarFormulario}
    aria-labelledby="titulo-interesse" aria-describedby="aviso-interesse">
    <label>Seu nome <input name="nome" autoComplete="name" required minLength={2} maxLength={120} disabled={pedido.isPending} /></label>
    <label>WhatsApp com DDD <input name="whatsapp" type="tel" autoComplete="tel" required maxLength={32} disabled={pedido.isPending} /></label>
    <div className="interesse-localizacao">
      <label>Município <input name="municipio" autoComplete="address-level2" required minLength={2} maxLength={120} disabled={pedido.isPending} /></label>
      <label>UF <select name="uf" autoComplete="address-level1" required defaultValue="" disabled={pedido.isPending}>
        <option value="">Selecione</option>{estados.map((uf) => <option key={uf}>{uf}</option>)}
      </select></label>
    </div>
    <p id="aviso-interesse">O agrônomo responsável usará seu número para falar sobre a Safra Clara.</p>
    <button type="submit" disabled={pedido.isPending}>{pedido.isPending ? "Enviando…" : "Enviar interesse"}</button>
    <div role="status" className="confirmacao">
      {pedido.isPending ? "Enviando seu interesse…" : pedido.isSuccess &&
        "Recebemos seu interesse. O agrônomo responsável poderá falar com você pelo WhatsApp."}
    </div>
    {pedido.error && <p role="alert" className="erro">{pedido.error instanceof ErroApi ? pedido.error.message :
      "Não foi possível enviar seu interesse agora. Tente novamente."}</p>}
  </form>;
}
