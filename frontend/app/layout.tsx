import type { ReactNode } from "react";
import { MARCA } from "../lib/marca";
import "./globals.css";
import Providers from "./providers";

export const metadata = { title: MARCA.nome, description: MARCA.descricao };

export default function Layout({ children }: { children: ReactNode }) {
  return <html lang="pt-BR"><body><Providers>{children}</Providers></body></html>;
}
