import { Suspense } from "react";
import { Dashboard } from "@/components/dashboard/dashboard";

export default function DashboardPage() {
  return (
    <Suspense
      fallback={<main className="flex flex-1 items-center justify-center text-slate-500">Loading your dashboard…</main>}
    >
      <Dashboard />
    </Suspense>
  );
}
