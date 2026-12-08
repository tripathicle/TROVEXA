import { useQuery } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";

import ErrorBanner from "../components/ErrorBanner";
import Spinner from "../components/Spinner";
import { api, errorMessage } from "../lib/api";
import type { Order } from "../lib/types";

function formatDate(value: string): string {
  return new Date(value).toLocaleString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export default function OrderDetail() {
  const { id } = useParams();
  const orderId = Number(id);
  const validId = Number.isInteger(orderId) && orderId > 0;

  const order = useQuery({
    queryKey: ["order", orderId],
    queryFn: async () => (await api.get<Order>(`/orders/${orderId}`)).data,
    enabled: validId,
  });

  if (!validId) {
    return (
      <section className="mx-auto max-w-3xl px-4 py-20 sm:px-6">
        <h1 className="font-display text-3xl font-semibold">Order not found</h1>
        <Link to="/orders" className="btn-primary mt-6">
          Back to orders
        </Link>
      </section>
    );
  }

  return (
    <section className="mx-auto w-full max-w-3xl px-4 py-14 sm:px-6">
      <Link to="/orders" className="text-sm text-ink/60 hover:underline">
        ← Back to orders
      </Link>

      {order.isPending ? (
        <div className="mt-8">
          <Spinner label="Loading order…" />
        </div>
      ) : null}
      {order.isError ? (
        <div className="mt-8">
          <ErrorBanner message={errorMessage(order.error, "Unable to load this order")} />
        </div>
      ) : null}

      {order.data ? (
        <>
          <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
            <h1 className="font-display text-3xl font-semibold tracking-tight">
              Order #{order.data.id}
            </h1>
            <span className="rounded-full bg-brand-100 px-3 py-1 text-xs font-semibold uppercase tracking-wide text-brand-800">
              {order.data.status}
            </span>
          </div>
          <p className="mt-2 text-sm text-ink/60">Placed {formatDate(order.data.created_at)}</p>

          <div className="card mt-8 p-6">
            <h2 className="text-lg font-semibold">Items</h2>
            <ul className="mt-4 divide-y divide-ink/10">
              {order.data.items.map((item) => (
                <li
                  key={item.product_id}
                  className="flex flex-wrap items-center justify-between gap-3 py-3 text-sm"
                >
                  <div>
                    <p className="font-medium">{item.product_name}</p>
                    <p className="mt-1 text-ink/60">
                      ${item.unit_price} × {item.quantity}
                    </p>
                  </div>
                  <span className="font-semibold">${item.line_total}</span>
                </li>
              ))}
            </ul>
            <div className="mt-4 flex items-center justify-between border-t border-ink/10 pt-4">
              <span className="font-medium">Total</span>
              <span className="text-lg font-semibold">${order.data.total}</span>
            </div>
          </div>

          <div className="card mt-4 p-6">
            <h2 className="text-lg font-semibold">Shipping address</h2>
            <p className="mt-2 whitespace-pre-line text-sm text-ink/70">
              {order.data.shipping_address}
            </p>
          </div>
        </>
      ) : null}
    </section>
  );
}
