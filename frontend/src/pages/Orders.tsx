import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";

import ErrorBanner from "../components/ErrorBanner";
import Spinner from "../components/Spinner";
import { api, errorMessage } from "../lib/api";
import type { Order } from "../lib/types";

function formatDate(value: string): string {
  return new Date(value).toLocaleDateString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
  });
}

export default function Orders() {
  const orders = useQuery({
    queryKey: ["orders"],
    queryFn: async () => (await api.get<Order[]>("/orders")).data,
  });

  return (
    <section className="mx-auto w-full max-w-4xl px-4 py-14 sm:px-6">
      <p className="eyebrow">History</p>
      <h1 className="mt-2 font-display text-3xl font-semibold tracking-tight sm:text-4xl">
        My orders
      </h1>
      <p className="mt-3 max-w-2xl text-ink/70">
        Order history is scoped to the signed-in customer by the API.
      </p>

      <div className="mt-8">
        {orders.isPending ? <Spinner label="Loading orders…" /> : null}
        {orders.isError ? (
          <ErrorBanner message={errorMessage(orders.error, "Unable to load your orders")} />
        ) : null}
        {orders.data && orders.data.length === 0 ? (
          <div className="card p-8 text-center">
            <p className="text-lg font-medium">No orders yet.</p>
            <Link to="/products" className="btn-primary mt-4">
              Start shopping
            </Link>
          </div>
        ) : null}

        {orders.data && orders.data.length > 0 ? (
          <ul className="space-y-4">
            {orders.data.map((order) => (
              <li key={order.id} className="card flex flex-wrap items-center gap-4 p-5">
                <div className="min-w-[10rem] flex-1">
                  <p className="font-medium">Order #{order.id}</p>
                  <p className="mt-1 text-sm text-ink/60">{formatDate(order.created_at)}</p>
                </div>
                <span className="rounded-full bg-brand-100 px-3 py-1 text-xs font-semibold uppercase tracking-wide text-brand-800">
                  {order.status}
                </span>
                <p className="min-w-20 text-right font-semibold">${order.total}</p>
                <Link to={`/orders/${order.id}`} className="btn-secondary px-4 py-2">
                  View
                </Link>
              </li>
            ))}
          </ul>
        ) : null}
      </div>
    </section>
  );
}
