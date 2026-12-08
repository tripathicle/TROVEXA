import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";

import ErrorBanner from "../components/ErrorBanner";
import Spinner from "../components/Spinner";
import { api, errorMessage } from "../lib/api";
import type { Cart as CartData, CartItem } from "../lib/types";

export default function Cart() {
  const queryClient = useQueryClient();

  const cart = useQuery({
    queryKey: ["cart"],
    queryFn: async () => (await api.get<CartData>("/cart")).data,
  });

  const updateItem = useMutation({
    mutationFn: async ({ id, quantity }: { id: number; quantity: number }) =>
      (await api.patch<CartItem>(`/cart/items/${id}`, { quantity })).data,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["cart"] });
    },
  });

  const removeItem = useMutation({
    mutationFn: async (id: number) => {
      await api.delete(`/cart/items/${id}`);
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["cart"] });
    },
  });

  const mutationError = updateItem.error ?? removeItem.error;

  return (
    <section className="mx-auto w-full max-w-6xl px-4 py-14 sm:px-6">
      <p className="eyebrow">Your bag</p>
      <h1 className="mt-2 font-display text-3xl font-semibold tracking-tight sm:text-4xl">Cart</h1>
      <p className="mt-3 max-w-2xl text-ink/70">
        Cart contents, stock limits, and line totals are enforced by the API.
      </p>

      <div className="mt-8">
        {cart.isPending ? <Spinner label="Loading your cart…" /> : null}
        {cart.isError ? (
          <ErrorBanner message={errorMessage(cart.error, "Unable to load your cart")} />
        ) : null}
        {mutationError ? (
          <div className="mb-4">
            <ErrorBanner message={errorMessage(mutationError, "Unable to update your cart")} />
          </div>
        ) : null}

        {cart.data && cart.data.items.length === 0 ? (
          <div className="card p-8 text-center">
            <p className="text-lg font-medium">Your cart is empty.</p>
            <Link to="/products" className="btn-primary mt-4">
              Browse products
            </Link>
          </div>
        ) : null}

        {cart.data && cart.data.items.length > 0 ? (
          <div className="grid gap-6 lg:grid-cols-[1.4fr_0.6fr] lg:items-start">
            <ul className="space-y-4">
              {cart.data.items.map((item) => (
                <li key={item.id} className="card flex flex-wrap items-center gap-4 p-5">
                  <div className="min-w-[12rem] flex-1">
                    <Link
                      to={`/products/${item.product_id}`}
                      className="font-medium hover:underline"
                    >
                      {item.name}
                    </Link>
                    <p className="mt-1 text-sm text-ink/60">${item.unit_price} each</p>
                  </div>

                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      className="btn-secondary h-9 w-9 px-0"
                      aria-label={`Decrease quantity for ${item.name}`}
                      onClick={() =>
                        updateItem.mutate({ id: item.id, quantity: item.quantity - 1 })
                      }
                      disabled={item.quantity <= 1 || updateItem.isPending}
                    >
                      −
                    </button>
                    <span aria-label="Quantity" className="min-w-6 text-center text-sm font-medium">
                      {item.quantity}
                    </span>
                    <button
                      type="button"
                      className="btn-secondary h-9 w-9 px-0"
                      aria-label={`Increase quantity for ${item.name}`}
                      onClick={() =>
                        updateItem.mutate({ id: item.id, quantity: item.quantity + 1 })
                      }
                      disabled={item.quantity >= item.stock || updateItem.isPending}
                    >
                      +
                    </button>
                  </div>

                  <p className="min-w-20 text-right font-semibold">${item.line_total}</p>

                  <button
                    type="button"
                    className="text-sm font-medium text-red-600 hover:underline"
                    aria-label={`Remove ${item.name}`}
                    onClick={() => removeItem.mutate(item.id)}
                    disabled={removeItem.isPending}
                  >
                    Remove
                  </button>
                </li>
              ))}
            </ul>

            <aside className="card p-6">
              <h2 className="text-lg font-semibold">Order summary</h2>
              <div className="mt-4 flex items-center justify-between text-sm text-ink/70">
                <span>Subtotal</span>
                <span className="text-base font-semibold text-ink">${cart.data.subtotal}</span>
              </div>
              <p className="mt-2 text-xs text-ink/50">
                Taxes and shipping are calculated at checkout.
              </p>
              <Link to="/checkout" className="btn-primary mt-5 w-full">
                Checkout
              </Link>
            </aside>
          </div>
        ) : null}
      </div>
    </section>
  );
}
