import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";

import ErrorBanner from "../components/ErrorBanner";
import Spinner from "../components/Spinner";
import { api, errorMessage } from "../lib/api";
import type { Cart as CartData, Order } from "../lib/types";

export default function Checkout() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const cart = useQuery({
    queryKey: ["cart"],
    queryFn: async () => (await api.get<CartData>("/cart")).data,
  });

  const createOrder = useMutation({
    mutationFn: async (shippingAddress: string) =>
      (await api.post<Order>("/orders", { shipping_address: shippingAddress })).data,
    onSuccess: (order) => {
      queryClient.removeQueries({ queryKey: ["cart"] });
      navigate(`/orders/${order.id}`);
    },
  });

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    createOrder.mutate(String(data.get("shipping_address") ?? "").trim());
  }

  return (
    <section className="mx-auto w-full max-w-4xl px-4 py-14 sm:px-6">
      <p className="eyebrow">Checkout</p>
      <h1 className="mt-2 font-display text-3xl font-semibold tracking-tight sm:text-4xl">
        Checkout
      </h1>
      <p className="mt-3 max-w-2xl text-ink/70">
        Checkout runs as a single database transaction that locks inventory and snapshots prices.
      </p>

      <div className="mt-8 grid gap-6 lg:grid-cols-[1.1fr_0.9fr] lg:items-start">
        <div>
          {cart.isPending ? <Spinner label="Loading your cart…" /> : null}
          {cart.isError ? (
            <ErrorBanner message={errorMessage(cart.error, "Unable to load your cart")} />
          ) : null}
          {cart.data && cart.data.items.length === 0 ? (
            <div className="card p-6">
              <p className="text-sm text-ink/65">Your cart is empty.</p>
              <Link to="/products" className="btn-primary mt-4">
                Browse products
              </Link>
            </div>
          ) : null}

          {cart.data && cart.data.items.length > 0 ? (
            <form className="card space-y-4 p-6" onSubmit={handleSubmit}>
              <h2 className="text-lg font-semibold">Shipping address</h2>
              {createOrder.isError ? (
                <ErrorBanner
                  message={errorMessage(createOrder.error, "Unable to place your order")}
                />
              ) : null}
              <label className="block text-sm font-medium">
                Shipping address
                <textarea
                  className="field mt-1.5 min-h-[120px]"
                  name="shipping_address"
                  minLength={5}
                  maxLength={500}
                  required
                  placeholder="Street, city, postcode, country"
                />
              </label>
              <button className="btn-primary" type="submit" disabled={createOrder.isPending}>
                {createOrder.isPending ? "Placing order…" : "Place order"}
              </button>
            </form>
          ) : null}
        </div>

        {cart.data && cart.data.items.length > 0 ? (
          <aside className="card p-6">
            <h2 className="text-lg font-semibold">Order summary</h2>
            <ul className="mt-4 space-y-2 text-sm text-ink/70">
              {cart.data.items.map((item) => (
                <li key={item.id} className="flex items-center justify-between gap-3">
                  <span>
                    {item.name} × {item.quantity}
                  </span>
                  <span>${item.line_total}</span>
                </li>
              ))}
            </ul>
            <div className="mt-4 flex items-center justify-between border-t border-ink/10 pt-4 text-sm">
              <span>Subtotal</span>
              <span className="text-base font-semibold">${cart.data.subtotal}</span>
            </div>
          </aside>
        ) : null}
      </div>
    </section>
  );
}
