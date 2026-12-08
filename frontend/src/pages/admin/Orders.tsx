import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import ErrorBanner from "../../components/ErrorBanner";
import Spinner from "../../components/Spinner";
import { api, errorMessage } from "../../lib/api";
import type { AdminOrder, AdminOrderListResponse } from "../../lib/types";

const NEXT_STATUS: Record<string, string[]> = {
  pending: ["paid", "processing", "cancelled"],
  paid: ["processing", "shipped", "cancelled"],
  processing: ["shipped", "cancelled"],
  shipped: ["delivered"],
  delivered: [],
  cancelled: [],
};

function OrderRow({ order }: { order: AdminOrder }) {
  const queryClient = useQueryClient();
  const [target, setTarget] = useState("");
  const options = NEXT_STATUS[order.status] ?? [];

  const update = useMutation({
    mutationFn: async (status: string) => {
      await api.patch(`/admin/orders/${order.id}`, { status });
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["admin", "orders"] });
      void queryClient.invalidateQueries({ queryKey: ["admin", "dashboard"] });
    },
  });

  return (
    <tr className="border-b border-ink/5 last:border-0">
      <td className="px-4 py-3">
        <p className="font-medium">#{order.id}</p>
        <p className="text-xs text-ink/50">{new Date(order.created_at).toLocaleDateString()}</p>
      </td>
      <td className="px-4 py-3">{order.customer_email}</td>
      <td className="px-4 py-3">
        <span className="rounded-full bg-brand-100 px-2 py-0.5 text-xs font-semibold uppercase tracking-wide text-brand-800">
          {order.status}
        </span>
      </td>
      <td className="px-4 py-3">${order.total}</td>
      <td className="px-4 py-3">
        {options.length === 0 ? (
          <span className="text-xs text-ink/50">Final state</span>
        ) : (
          <div className="flex items-center gap-2">
            <select
              className="field py-1.5"
              aria-label={`New status for order ${order.id}`}
              value={target}
              onChange={(event) => setTarget(event.target.value)}
            >
              <option value="">Change status…</option>
              {options.map((status) => (
                <option key={status} value={status}>
                  {status}
                </option>
              ))}
            </select>
            <button
              type="button"
              className="btn-secondary px-3 py-1.5"
              onClick={() => {
                update.mutate(target, { onSuccess: () => setTarget("") });
              }}
              disabled={!target || update.isPending}
            >
              Update
            </button>
          </div>
        )}
        {update.isError ? (
          <p className="mt-1 text-xs text-red-600">
            {errorMessage(update.error, "Unable to update status")}
          </p>
        ) : null}
      </td>
    </tr>
  );
}

export default function AdminOrders() {
  const orders = useQuery({
    queryKey: ["admin", "orders"],
    queryFn: async () =>
      (
        await api.get<AdminOrderListResponse>("/admin/orders", {
          params: { page_size: 100 },
        })
      ).data,
  });

  return (
    <div>
      <h1 className="font-display text-2xl font-semibold tracking-tight">Orders</h1>
      <p className="mt-2 text-ink/70">
        Status changes are limited to server-validated transitions.
      </p>

      {orders.isPending ? <Spinner label="Loading orders…" /> : null}
      {orders.isError ? (
        <ErrorBanner message={errorMessage(orders.error, "Unable to load orders")} />
      ) : null}

      {orders.data && orders.data.items.length === 0 ? (
        <p className="card mt-6 p-6 text-sm text-ink/60">No orders yet.</p>
      ) : null}

      {orders.data && orders.data.items.length > 0 ? (
        <div className="card mt-6 overflow-x-auto">
          <table className="w-full min-w-[44rem] text-left text-sm">
            <thead className="border-b border-ink/10 text-ink/60">
              <tr>
                <th className="px-4 py-3 font-medium">Order</th>
                <th className="px-4 py-3 font-medium">Customer</th>
                <th className="px-4 py-3 font-medium">Status</th>
                <th className="px-4 py-3 font-medium">Total</th>
                <th className="px-4 py-3 font-medium">Transition</th>
              </tr>
            </thead>
            <tbody>
              {orders.data.items.map((order) => (
                <OrderRow key={order.id} order={order} />
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </div>
  );
}
