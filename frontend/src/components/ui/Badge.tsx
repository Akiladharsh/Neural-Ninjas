import type { ReactNode } from "react";

export function Badge({ children, tone = "neutral" }: { children: ReactNode; tone?: string }) {
  return <span className={`badge inline-flex items-center rounded-full badge-${tone}`}>{children}</span>;
}

