"use client";

import { useEffect, type ReactNode } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import { enviar, ErroApi } from "../lib/api";
import { usarConsulta } from "../lib/consultas";
import type { Usuario } from "../lib/contratos";
import { usarEventos } from "../lib/eventos";
import { MARCA } from "../lib/marca";

const menus = {
  produtor: [["", "Visão geral"], ["/aplicacoes", "Aplicações"], ["/estoque", "Estoque"], ["/ocorrencias", "Ocorrências"]],
  agronomo: [["", "Visão geral"], ["/aprovacoes", "Aprovações"], ["/produtores", "Produtores e fazendas"], ["/interesses", "Interessados"]],
};

function Fluxo({ children }: { children: ReactNode }) {
  usarEventos(useQueryClient());
  return children;
}

export default function Area({ papel, children }: { papel: Usuario["papel"]; children: ReactNode }) {
  const sessao = usarConsulta<Usuario>(["sessao"], "/auth/me");
  const router = useRouter();
  const rota = usePathname();
  const cliente = useQueryClient();

  useEffect(() => {
    if (sessao.error instanceof ErroApi && sessao.error.status === 401) router.replace("/login");
    if (sessao.data && sessao.data.papel !== papel) router.replace("/" + sessao.data.papel);
  }, [sessao.error, sessao.data, papel, router]);

  async function sair() {
    await enviar("/auth/logout");
    cliente.clear();
    router.replace("/login");
  }

  if (sessao.isError) return <main><p role="alert">{sessao.error.message}</p><Link href="/login">Voltar ao login</Link></main>;
  if (sessao.data?.papel !== papel) return <main><p>Verificando sessão…</p></main>;

  return <Fluxo><div className="estrutura" data-papel={papel}>
    <a className="pular-conteudo" href="#conteudo-app">Ir para o conteúdo</a>
    <aside className="area-lateral"><Link href={"/" + papel} className="marca">
      <span aria-hidden="true" className="marca-simbolo" />{MARCA.nome}
    </Link>
      <nav aria-label="Menu principal">{menus[papel].map(([sufixo, nome]) => {
        const href = "/" + papel + sufixo;
        return <Link href={href} key={href} aria-current={rota === href ? "page" : undefined}>{nome}</Link>;
      })}</nav>
      <div className="conta"><span>{sessao.data.nome}</span><button className="secundario" onClick={sair}>Sair</button></div>
    </aside>
    <main className="conteudo" id="conteudo-app" tabIndex={-1}>{children}</main>
  </div></Fluxo>;
}
