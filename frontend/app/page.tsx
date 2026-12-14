import Image from "next/image";
import Link from "next/link";
import { MARCA } from "../lib/marca";
import InteresseForm from "./interesse-form";
import "./landing.css";

const etapas = [
  { titulo: "Planeje a aplicação", texto: "Informe o talhão, o alvo, o produto, a dose proposta e a data prevista." },
  { titulo: "Envie para o agrônomo", texto: "Confira as observações sobre o plano e acompanhe a decisão na fila de revisão." },
  { titulo: "Registre a execução", texto: "Após a aprovação, informe quando aplicou. O estoque e a carência são atualizados a partir desse registro." },
];

export default function Home() {
  return <div className="landing">
    <a href="#inicio" className="pular-conteudo">Ir para o conteúdo</a>
    <header className="landing-cabecalho landing-limite">
      <Link href="/" className="marca"><span className="marca-simbolo" aria-hidden="true" />{MARCA.nome}</Link>
      <nav aria-label="Menu do site">
        <a href="#como-funciona">Como funciona</a>
        <a href="#interesse">Tenho interesse</a>
        <a href="#para-quem">Para quem é</a>
      </nav>
      <Link href="/login" className="botao secundario">Entrar <span aria-hidden="true">↗</span></Link>
    </header>

    <main id="inicio" tabIndex={-1}>
      <section className="landing-hero landing-limite" aria-labelledby="titulo-inicio">
        <div className="landing-hero-texto">
          <h1 id="titulo-inicio">Caderno de campo para <em>agricultura</em></h1>
          <p>Planeje aplicações por cultura, encaminhe para o agrônomo e acompanhe a carência por talhão.</p>
          <div className="landing-acoes">
            <a className="botao" href="#interesse">Tenho interesse <span aria-hidden="true">↓</span></a>
            <a className="landing-link" href="#como-funciona">Ver como funciona <span aria-hidden="true">↓</span></a>
          </div>
        </div>
        <div className="landing-foto">
          <Image src="/safra-clara/cafezal.webp" alt="" width={1536} height={1024} preload
            sizes="(max-width: 760px) calc(100vw - 2rem), (max-width: 1400px) 53vw, 690px" />
        </div>
      </section>

      <section className="landing-fluxo" id="como-funciona" aria-labelledby="titulo-fluxo">
        <div className="landing-fluxo-grid landing-limite">
          <div>
            <h2 id="titulo-fluxo">Como funciona</h2>
            <ol className="landing-etapas">
              {etapas.map((etapa) => <li key={etapa.titulo}><h3>{etapa.titulo}</h3><p>{etapa.texto}</p></li>)}
            </ol>
          </div>
          <figure className="landing-produto">
            <Image src="/safra-clara/painel.webp" alt="Fila da Safra Clara com uma aplicação pendente e os motivos da revisão"
              width={1280} height={850} sizes="(max-width: 820px) calc(100vw - 2rem), (max-width: 1400px) 58vw, 810px" />
            <figcaption>Tela de aprovações com dados de demonstração.</figcaption>
          </figure>
        </div>
      </section>

      <section className="landing-interesse" id="interesse" aria-labelledby="titulo-interesse">
        <div className="landing-limite landing-interesse-grid">
          <h2 id="titulo-interesse">Quer conhecer a Safra Clara na sua fazenda?</h2>
          <InteresseForm />
        </div>
      </section>

      <section className="landing-perfis" id="para-quem" aria-labelledby="titulo-perfis">
        <div className="landing-limite">
          <h2 id="titulo-perfis">Para quem é</h2>
          <div className="landing-perfis-grid">
            <div><h3>Para produtores</h3><p>Organize talhões de café, milho, soja e outras culturas. Planeje aplicações, registre ocorrências e acompanhe o estoque.</p></div>
            <div><h3>Para agrônomos</h3><p>Consulte as fazendas que você atende, revise os motivos de cada pendência e acompanhe as decisões.</p></div>
          </div>
          <Link href="/login" className="botao">Entrar na Safra Clara <span aria-hidden="true">↗</span></Link>
        </div>
      </section>
    </main>

    <footer className="landing-rodape landing-limite">
      <Link href="/" className="marca"><span className="marca-simbolo" aria-hidden="true" />{MARCA.nome}</Link>
      <a href="#inicio">Voltar ao início <span aria-hidden="true">↑</span></a>
    </footer>
  </div>;
}
