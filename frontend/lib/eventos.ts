"use client";

import { useEffect } from "react";
import type { QueryClient } from "@tanstack/react-query";
import { API } from "./api";

const consultas = ["aplicacoes", "estoque", "carencia", "ocorrencias", "previa"];

export function usarEventos(cliente: QueryClient) {
  useEffect(() => {
    const canal = new EventSource(API + "/eventos", { withCredentials: true });
    const sincronizar = () => {
      for (const chave of [...consultas, "resumo", "fila"]) void cliente.invalidateQueries({ queryKey: [chave] });
    };
    canal.onopen = sincronizar;
    canal.addEventListener("sincronizar", sincronizar);
    canal.onmessage = ({ data }) => {
      const { fazenda_id } = JSON.parse(data) as { fazenda_id: string };
      for (const chave of [...consultas, "fila"]) void cliente.invalidateQueries({ queryKey: [chave, fazenda_id] });
      void cliente.invalidateQueries({ queryKey: ["resumo"] });
    };
    return () => canal.close();
  }, [cliente]);
}
