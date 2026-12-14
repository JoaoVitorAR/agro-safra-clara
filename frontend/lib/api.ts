export const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export class ErroApi extends Error {
  constructor(public status: number, mensagem: string) { super(mensagem); }
}

export async function api<T>(caminho: string, opcoes?: RequestInit): Promise<T> {
  const resposta = await fetch(API + caminho, { ...opcoes, credentials: "include" });
  if (!resposta.ok) {
    const dados = await resposta.json().catch(() => null);
    const detalhe = dados?.detail;
    const mensagem = typeof detalhe === "string" ? detalhe :
      Array.isArray(detalhe) ? "Confira os campos e tente novamente." : "Não foi possível concluir a operação.";
    if (resposta.status === 401 && caminho !== "/auth/login" && caminho !== "/auth/me") {
      window.location.assign("/login");
    }
    throw new ErroApi(resposta.status, mensagem);
  }
  return resposta.status === 204 ? undefined as T : resposta.json();
}

export function enviar<T>(caminho: string, dados?: unknown) {
  return api<T>(caminho, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: dados === undefined ? undefined : JSON.stringify(dados),
  });
}
