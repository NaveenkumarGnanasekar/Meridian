import { Link, Navigate, Route, Routes } from "react-router-dom";
import { useState } from "react";
import { ROLES, canOpen, type Role } from "./auth/roles";
import PipelinePage from "./pages/PipelinePage";
import CopilotPage from "./pages/CopilotPage";
import CrosssellPage from "./pages/CrosssellPage";
import ValuePage from "./pages/ValuePage";
import LeaderboardPage from "./pages/LeaderboardPage";
import TerritoryPage from "./pages/TerritoryPage";
import RatesPage from "./pages/RatesPage";
import ExecutivePage from "./pages/ExecutivePage";
import AdminPage from "./pages/AdminPage";

const PAGES = [
        { id: "pipeline", label: "Lead pipeline", element: <PipelinePage /> },
        { id: "copilot", label: "Officer co-pilot", element: <CopilotPage /> },
        { id: "crosssell", label: "Cross-sell call list", element: <CrosssellPage /> },
        { id: "value", label: "Customer value tiers", element: <ValuePage /> },
        { id: "leaderboard", label: "Branch leaderboard", element: <LeaderboardPage /> },
        { id: "territory", label: "Territory map", element: <TerritoryPage /> },
        { id: "rates", label: "Market rates and win chance", element: <RatesPage /> },
        { id: "executive", label: "Executive overview", element: <ExecutivePage /> },
        { id: "admin", label: "Admin and model health", element: <AdminPage /> },
];

export default function App() {
  // TODO: replace with real login; the role selector is for development only
  const [role, setRole] = useState<Role>("officer");
  const allowed = PAGES.filter((p) => canOpen(role, p.id));
  return (
    <div style={{ display: "grid", gridTemplateColumns: "240px 1fr", height: "100vh" }}>
      <nav style={{ padding: 16 }}>
        <h2>Meridian</h2>
        <select value={role} onChange={(e) => setRole(e.target.value as Role)}>{ROLES.map((r) => <option key={r}>{r}</option>)}</select>
        <ul>{allowed.map((p) => <li key={p.id}><Link to={"/" + p.id}>{p.label}</Link></li>)}</ul>
      </nav>
      <main style={{ padding: 24 }}>
        <Routes>
          {allowed.map((p) => <Route key={p.id} path={"/" + p.id} element={p.element} />)}
          <Route path="*" element={<Navigate to={allowed.length ? "/" + allowed[0].id : "/"} />} />
        </Routes>
      </main>
    </div>
  );
}
