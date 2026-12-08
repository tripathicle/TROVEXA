import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";

import ErrorBanner from "../../components/ErrorBanner";
import Spinner from "../../components/Spinner";
import { api, errorMessage } from "../../lib/api";
import type { DashboardStats } from "../../lib/types";

function Stat({
  label,
  value,
  testId,
}: {
  label: string;
  value: string | number;
  testId: string;
}) {
  return (
    <div className="card p-5">
      <p className="text-sm text-ink/60">{label}</p>
      <p className="mt-1 text-2xl font-semibold" data-testid={testId}>
        {value}
      </p>
    </div>
  );
}

export default function AdminDashboard() {
  const dashboard = useQuery({
    queryKey: ["admin", "dashboard"],
    queryFn: async () => (await api.get<DashboardStats>("/admin/dashboard")).data,
  });

  return (
    <div>
      <h1 className="font-display text-2xl font-semibold tracking-tight">Dashboard</h1>
      <p className="mt-2 text-ink/70">Live product, inventory, order, and revenue totals.</p>

      {dashboard.isPending ? <Spinner label="Loading dashboard…" /> : null}
      {dashboard.isError ? (
        <ErrorBanner message={errorMessage(dashboard.error, "Unable to load dashboard")} />
      ) : null}

      {dashboard.data ? (
        <>
          <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <Stat label="Products" value={dashboard.data.product_count} testId="stat-products" />
            <Stat label="Orders" value={dashboard.data.order_count} testId="stat-orders" />
            <Stat
              label="Low stock (<5)"
              value={dashboard.data.low_stock_count}
              testId="stat-low-stock"
            />
            <Stat
              label="Revenue (paid)"
              value={`$${dashboard.data.revenue}`}
              testId="stat-revenue"
            />
          </div>

          <div className="card mt-4 p-5">
            <h2 className="text-lg font-semibold">Orders by status</h2>
            <dl className="mt-3 grid gap-2 text-sm sm:grid-cols-3">
              {Object.entries(dashboard.data.orders_by_status).map(([status, count]) => (
                <div key={status} className="flex items-center justify-between gap-3">
                  <dt className="capitalize text-ink/60">{status}</dt>
                  <dd className="font-medium">{count}</dd>
                </div>
              ))}
            </dl>
          </div>

          <div className="mt-4 flex flex-wrap gap-2">
            <Link to="/admin/products" className="btn-secondary px-4 py-2">
              Manage products
            </Link>
            <Link to="/admin/orders" className="btn-secondary px-4 py-2">
              Manage orders
            </Link>
          </div>
        </>
      ) : null}
    </div>
  );
}
