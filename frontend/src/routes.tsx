import { Navigate, Route, Routes } from "react-router-dom";
import { AuditPage } from "./features/audit/AuditPage";
import { DashboardPage } from "./features/dashboard/DashboardPage";
import { ObligationsPage } from "./features/obligations/ObligationsPage";
import { ReviewPage } from "./features/review/ReviewPage";

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<DashboardPage />} />
      <Route path="/obligations" element={<ObligationsPage />} />
      <Route path="/review" element={<ReviewPage />} />
      <Route path="/audit" element={<AuditPage />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

