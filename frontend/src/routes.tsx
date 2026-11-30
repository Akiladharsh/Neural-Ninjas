import { createBrowserRouter, Navigate } from "react-router";
import { AppLayout } from "./pages/App";
import { LoadingPage } from "./pages/LoadingPage";

export const router = createBrowserRouter([
  {
    Component: AppLayout,
    HydrateFallback: LoadingPage,
    children: [
      {
        index: true,
        lazy: async () => ({ Component: (await import("./features/dashboard/DashboardPage")).DashboardPage })
      },
      {
        path: "circulars",
        lazy: async () => ({ Component: (await import("./features/circulars/CircularsPage")).CircularsPage })
      },
      {
        path: "obligations",
        lazy: async () => ({ Component: (await import("./features/obligations/ObligationsPage")).ObligationsPage })
      },
      {
        path: "findings",
        lazy: async () => ({ Component: (await import("./features/findings/FindingsPage")).FindingsPage })
      },
      {
        path: "review",
        lazy: async () => ({ Component: (await import("./features/review/ReviewPage")).ReviewPage })
      },
      {
        path: "audit",
        lazy: async () => ({ Component: (await import("./features/audit/AuditPage")).AuditPage })
      },
      {
        path: "qa",
        lazy: async () => ({ Component: (await import("./features/qa/QAPage")).QAPage })
      },
      {
        path: "pii",
        lazy: async () => ({ Component: (await import("./features/pii/PIIPage")).PIIPage })
      },
      { path: "*", Component: () => <Navigate to="/" replace /> }
    ]
  }
]);
