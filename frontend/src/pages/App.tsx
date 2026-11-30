import { useQuery } from "@tanstack/react-query";
import { NavLink, Outlet } from "react-router";
import { ShieldCheck } from "lucide-react";
import { getHealth } from "../api/endpoints";

const navigation = [
  { to: "/", label: "Dashboard" },
  { to: "/circulars", label: "Circulars" },
  { to: "/obligations", label: "Obligations" },
  { to: "/findings", label: "Findings" },
  { to: "/review", label: "Officer review" },
  { to: "/audit", label: "Audit trail" },
  { to: "/qa", label: "Q&A" },
  { to: "/pii", label: "PII scan" }
];

export function AppLayout() {
  const health = useQuery({ queryKey: ["health"], queryFn: getHealth });

  return (
    <div className="app-shell">
      <header className="topbar">
        <NavLink to="/" className="brand">
          <span className="brand-mark"><ShieldCheck size={20} /></span>
          <span><strong>Regulatory Copilot</strong><small>Compliance workspace</small></span>
        </NavLink>
        <nav>{navigation.map((item) => <NavLink key={item.to} to={item.to} end={item.to === "/"}>{item.label}</NavLink>)}</nav>
      </header>
      {health.data?.mode === "offline" && (
        <div className="notice offline-banner" role="status">
          OFFLINE mode — extraction is heuristic, not AI-generated. Verify all obligations and citations.
        </div>
      )}
      <Outlet />
      <footer>Human-reviewed by design · AI analysis is not legal advice</footer>
    </div>
  );
}

