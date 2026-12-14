"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import { enviar } from "../../lib/api";
import type { Usuario } from "../../lib/contratos";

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
    <section className="login-marca"><span className="marca">Talhão</span><p>Caderno de campo<br />para produtores de café.</p></section>
    <section className="login-painel"><form onSubmit={entrar} className="formulario">
      <h1>Entrar no Talhão</h1>
      <label>E-mail<input name="email" type="email" autoComplete="username" required /></label>
      <label>Senha<input name="senha" type="password" autoComplete="current-password" required /></label>
      {erro && <p role="alert" className="erro">{erro}</p>}
      <button disabled={enviando}>{enviando ? "Entrando…" : "Entrar"}</button>
    </form></section>
  </main>;
}
