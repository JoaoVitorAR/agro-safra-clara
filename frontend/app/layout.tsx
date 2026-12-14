import type { ReactNode } from "react";
import "./globals.css";
import Providers from "./providers";

export const metadata = { title: "Talhão", description: "Caderno de campo para produtores de café" };

export default function Layout({ children }: { children: ReactNode }) {
  return <html lang="pt-BR"><body><Providers>{children}</Providers></body></html>;
}
