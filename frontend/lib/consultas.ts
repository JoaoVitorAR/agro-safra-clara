"use client";

import { useQuery } from "@tanstack/react-query";
import { api } from "./api";
import type { Fazenda } from "./contratos";

export function usarConsulta<T>(chave: readonly string[], caminho: string, habilitada = true) {
  return useQuery({ queryKey: chave, queryFn: ({ signal }) => api<T>(caminho, { signal }), enabled: habilitada });
}

export function selecionarFazenda(fazendas: readonly Fazenda[], escolhida?: string, inicial?: string): string | undefined {
  return fazendas.find((fazenda) => fazenda.id === escolhida)?.id
    ?? fazendas.find((fazenda) => fazenda.id === inicial)?.id
    ?? fazendas[0]?.id;
}

export function diaAtual() {
  return new Intl.DateTimeFormat("sv-SE", {
    timeZone: "America/Sao_Paulo", year: "numeric", month: "2-digit", day: "2-digit",
  }).format(new Date());
}

export function formatarData(dia: string) {
  return new Intl.DateTimeFormat("pt-BR", { timeZone: "UTC" }).format(new Date(dia + "T00:00:00Z"));
}
