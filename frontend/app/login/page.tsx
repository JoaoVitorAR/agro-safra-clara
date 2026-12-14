"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import { enviar } from "../../lib/api";
import type { Usuario } from "../../lib/contratos";
import { MARCA } from "../../lib/marca";

export default function Login() {
  const [erro, definirErro] = useState("");
  const [enviando, definirEnviando] = useState(false);
  const router = useRouter();
  const cliente = useQueryClient();

  async function entrar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    const dados = Object.fromEntries(new FormData(evento.currentTarget));
    definirErro("");
    definirEnviando(true);
    try {
      const usuario = await enviar<Usuario>("/auth/login", dados);
      cliente.clear();
      router.replace("/" + usuario.papel);
    } catch (falha) {
      definirErro(falha instanceof Error ? falha.message : "Não foi possível entrar.");
    } finally {
      definirEnviando(false);
    }
  }

  return <main className="login">
    <div className="login-marca">
      <Link href="/" className="marca"><span aria-hidden="true" className="marca-simbolo" />{MARCA.nome}</Link>
      <p>{MARCA.descricao}</p>
    </div>
    <section className="login-painel" aria-labelledby="login-titulo">
      <Link className="login-voltar" href="/"><span aria-hidden="true">←</span> Voltar ao site</Link>
      <form onSubmit={entrar} className="formulario" aria-busy={enviando}>
        <h1 id="login-titulo">Entrar na Safra Clara</h1>
        <label>E-mail<input name="email" type="email" autoComplete="username" required /></label>
        <label>Senha<input name="senha" type="password" autoComplete="current-password" required /></label>
        <div className="login-feedback" role="status">{enviando && "Entrando…"}</div>
        {erro && <p role="alert" className="erro">{erro}</p>}
        <button disabled={enviando}>{enviando ? "Entrando…" : "Entrar"}</button>
      </form>
    </section>
  </main>;
}
