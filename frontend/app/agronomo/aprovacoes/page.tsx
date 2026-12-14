import { Aprovacoes } from "../painel";

export default async function Pagina({ searchParams }: { searchParams: Promise<{ fazenda?: string | string[] }> }) {
  const { fazenda } = await searchParams;
  const fazendaInicial = typeof fazenda === "string" ? fazenda : undefined;
  return <Aprovacoes key={fazendaInicial} fazendaInicial={fazendaInicial} />;
}
