import type { HTMLAttributes, ReactNode } from "react";

export function Card({ children, ...props }: HTMLAttributes<HTMLElement> & { children: ReactNode }) {
  return (
    <section className="card rounded-xl border bg-white shadow-sm" {...props}>
      {children}
    </section>
  );
}

