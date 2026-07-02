import { Suspense, lazy } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Toaster } from "react-hot-toast";
import { ErrorBoundary } from "@/components/ErrorBoundary";
import { AppLayout } from "@/components/Layout";
import { PageSkeleton } from "@/components/ui";

// Auth pages — small, not lazy-loaded (fast initial render)
import { LoginPage }    from "@/pages/LoginPage";
import { RegisterPage } from "@/pages/RegisterPage";
import { LandingPage }  from "@/pages/LandingPage";

// Authed pages — lazy-loaded so the initial bundle is smaller
const DashboardPage    = lazy(() => import("@/pages/DashboardPage").then((m) => ({ default: m.DashboardPage })));
const ChatPage         = lazy(() => import("@/pages/ChatPage").then((m) => ({ default: m.ChatPage })));
const CareerRoadmapPage = lazy(() => import("@/pages/CareerRoadmapPage").then((m) => ({ default: m.CareerRoadmapPage })));
const ResumePage       = lazy(() => import("@/pages/ResumePage").then((m) => ({ default: m.ResumePage })));
const ProfilePage      = lazy(() => import("@/pages/ProfilePage").then((m) => ({ default: m.ProfilePage })));
const AIRoadmapPage    = lazy(() => import("@/pages/AIRoadmapPage").then((m) => ({ default: m.AIRoadmapPage })));

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      staleTime: 30_000,
    },
    mutations: {
      // surface errors to the toast layer in the mutating hooks, not here
    },
  },
});

function AuthedRoutes() {
  return (
    <AppLayout>
      <Suspense fallback={<PageSkeleton />}>
        <Routes>
          <Route path="/dashboard"   element={<DashboardPage />} />
          <Route path="/chat"        element={<ChatPage />} />
          <Route path="/roadmap"     element={<CareerRoadmapPage />} />
          <Route path="/ai-roadmap"  element={<AIRoadmapPage />} />
          <Route path="/resume"      element={<ResumePage />} />
          <Route path="/profile"     element={<ProfilePage />} />
          <Route path="*"            element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </Suspense>
    </AppLayout>
  );
}

export default function App() {
  return (
    <ErrorBoundary>
      <QueryClientProvider client={queryClient}>
        <BrowserRouter>
          <Toaster
            position="bottom-right"
            toastOptions={{
              style: {
                background: "rgba(20,20,37,0.95)",
                color: "#f0f0ff",
                border: "1px solid rgba(255,255,255,0.1)",
                borderRadius: "12px",
                backdropFilter: "blur(20px)",
                fontSize: "14px",
              },
            }}
          />
          <Routes>
            <Route path="/"         element={<LandingPage />} />
            <Route path="/login"    element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/*"        element={<AuthedRoutes />} />
          </Routes>
        </BrowserRouter>
      </QueryClientProvider>
    </ErrorBoundary>
  );
}
