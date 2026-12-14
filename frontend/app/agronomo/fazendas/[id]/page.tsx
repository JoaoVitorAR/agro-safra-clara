import { FazendaDetalhe } from "../../painel";
export default async function Pagina({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <FazendaDetalhe id={id} />;
}
