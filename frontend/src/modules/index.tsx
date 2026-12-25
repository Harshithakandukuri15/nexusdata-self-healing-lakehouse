import { lazy, Suspense } from "react";
import { Loading } from "./shared";

const Business = lazy(() => import("./Business"));
const Quality = lazy(() => import("./Quality"));
const Anomalies = lazy(() => import("./Anomalies"));
const Recovery = lazy(() => import("./Recovery"));
const Cloud = lazy(() => import("./Cloud"));
const Performance = lazy(() => import("./Performance"));
const Reports = lazy(() => import("./Reports"));

const modules = {
  business: Business,
  quality: Quality,
  anomalies: Anomalies,
  recovery: Recovery,
  cloud: Cloud,
  performance: Performance,
  reports: Reports
};

export default function DashboardModule({
  page
}: {
  page: string;
}) {
  const Module = modules[page as keyof typeof modules];

  if (!Module) {
    return <p>Unknown dashboard module.</p>;
  }

  return (
    <Suspense fallback={<Loading />}>
      <Module />
    </Suspense>
  );
}
