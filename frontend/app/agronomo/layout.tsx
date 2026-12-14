import type { ReactNode } from "react";
import Area from "../area";
export default function Layout({ children }: { children: ReactNode }) {
  return <Area papel="agronomo">{children}</Area>;
}
