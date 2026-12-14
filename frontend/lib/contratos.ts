export type Usuario = { id: string; nome: string; email: string; papel: "produtor" | "agronomo" };
export type Fazenda = { id: string; nome: string; municipio: string; uf: string };
export type Talhao = { id: string; nome: string; area_ha: number };
export type Produto = { id: string; nome_comercial: string; ingrediente_ativo: string; unidade: string; exemplo: boolean };
export type Aplicacao = {
  id: string; produto_id: string; talhao_id: string; data_aplicacao: string; status: string;
  origem: string; praga_alvo: string | null; dose_ha: number; motivos_pendencia: string[];
  motivo_recusa: string | null; observacao: string | null;
};
export type Estoque = {
  produto_id: string; nome_comercial: string; quantidade: string; unidade: string;
  fazenda_id: string; fazenda_nome?: string;
};
export type Ocorrencia = {
  id: string; talhao_id: string; praga: string; severidade: string; observada_em: string; observacao: string | null;
};
export type Carencia = {
  talhao_id: string; nome: string; data_fim: string | null;
  situacao: "sem_aplicacoes" | "indeterminada" | "em_carencia" | "encerrada";
};
export type Resumo = {
  pendencias_por_fazenda: { fazenda_id: string; nome: string; quantidade: number }[];
  estoque_baixo: Estoque[]; aplicacoes_por_origem: Record<string, number>;
};
export type Validacao = { aprovada: boolean; motivos_pendencia: string[] };
