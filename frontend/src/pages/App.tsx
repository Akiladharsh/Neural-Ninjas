import { NavLink } from "react-router-dom";
import { ShieldCheck } from "lucide-react";
import { AppRoutes } from "../routes";

const navigation = [
  { to: "/", label: "Dashboard" },
  { to: "/obligations", label: "Findings" },
  { to: "/review", label: "Officer review" },
  { to: "/audit", label: "Audit trail" }
];

export default function App() {
  return (
    <div className="app-shell">
      <header className="topbar">
        <NavLink to="/" className="brand">
          <span className="brand-mark"><ShieldCheck size={20} /></span>
          <span><strong>Regulatory Copilot</strong><small>Compliance workspace</small></span>
        </NavLink>
        <nav>{navigation.map((item) => <NavLink key={item.to} to={item.to} end={item.to === "/"}>{item.label}</NavLink>)}</nav>
      </header>
      <AppRoutes />
      <footer>Human-reviewed by design · AI analysis is not legal advice</footer>
    </div>
  );
}

