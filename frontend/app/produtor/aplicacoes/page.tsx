import Caderno from "../../caderno";

export default async function Pagina({ searchParams }: { searchParams: Promise<{ fazenda?: string | string[] }> }) {
  const { fazenda } = await searchParams;
  const fazendaInicial = typeof fazenda === "string" ? fazenda : undefined;
  return <Caderno key={fazendaInicial} area="aplicacoes" fazendaInicial={fazendaInicial} />;
}
