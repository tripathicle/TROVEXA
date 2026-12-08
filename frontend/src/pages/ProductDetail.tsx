import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import ErrorBanner from "../components/ErrorBanner";
import Spinner from "../components/Spinner";
import { api, errorMessage } from "../lib/api";
import { useAuth } from "../lib/auth";
import type { ProductDetail as ProductDetailData, ReviewListResponse } from "../lib/types";

export default function ProductDetail() {
  const { id } = useParams();
  const productId = Number(id);
  const validId = Number.isInteger(productId) && productId > 0;
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { user } = useAuth();
  const [feedback, setFeedback] = useState<{ error: boolean; text: string } | null>(null);

  const product = useQuery({
    queryKey: ["product", productId],
    queryFn: async () => (await api.get<ProductDetailData>(`/products/${productId}`)).data,
    enabled: validId,
  });

  const reviews = useQuery({
    queryKey: ["reviews", productId],
    queryFn: async () =>
      (await api.get<ReviewListResponse>(`/products/${productId}/reviews`)).data,
    enabled: validId,
  });

  const addToCart = useMutation({
    mutationFn: async () => api.post("/cart/items", { product_id: productId, quantity: 1 }),
    onSuccess: () => {
      setFeedback({ error: false, text: "Added to your cart." });
      void queryClient.invalidateQueries({ queryKey: ["cart"] });
    },
    onError: (error) =>
      setFeedback({
        error: true,
        text: errorMessage(error, "Unable to add this item to your cart"),
      }),
  });

  const createReview = useMutation({
    mutationFn: async (payload: { rating: number; title: string; body: string }) =>
      api.post(`/products/${productId}/reviews`, payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["reviews", productId] });
      void queryClient.invalidateQueries({ queryKey: ["product", productId] });
    },
  });

  function handleAddToCart() {
    if (!user) {
      navigate(`/login?next=/products/${productId}`);
      return;
    }
    addToCart.mutate();
  }

  function handleReview(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    createReview.mutate(
      {
        rating: Number(data.get("rating")),
        title: String(data.get("title") ?? "").trim(),
        body: String(data.get("body") ?? "").trim(),
      },
      { onSuccess: () => form.reset() },
    );
  }

  if (!validId) {
    return (
      <section className="mx-auto max-w-3xl px-4 py-20 sm:px-6">
        <h1 className="font-display text-3xl font-semibold">Product not found</h1>
        <Link to="/products" className="btn-primary mt-6">
          Back to products
        </Link>
      </section>
    );
  }

  if (product.isPending) {
    return (
      <section className="mx-auto max-w-6xl px-4 py-20 sm:px-6">
        <Spinner label="Loading product…" />
      </section>
    );
  }

  if (product.isError || !product.data) {
    return (
      <section className="mx-auto max-w-3xl px-4 py-20 sm:px-6">
        <ErrorBanner message={errorMessage(product.error, "Unable to load this product")} />
        <Link to="/products" className="btn-secondary mt-6">
          Back to products
        </Link>
      </section>
    );
  }

  const item = product.data;

  return (
    <section className="mx-auto w-full max-w-6xl px-4 py-14 sm:px-6">
      <nav className="text-sm text-ink/50">
        <Link to="/products" className="hover:underline">
          Products
        </Link>
        <span className="mx-2">/</span>
        <span>{item.category.name}</span>
      </nav>

      <div className="mt-6 grid gap-10 lg:grid-cols-[1.1fr_0.9fr]">
        <div className="card overflow-hidden">
          <div className="aspect-[4/3] bg-brand-100">
            {item.image_url ? (
              <img src={item.image_url} alt={item.name} className="h-full w-full object-cover" />
            ) : (
              <div className="grid h-full place-items-center font-display text-2xl font-semibold text-brand-700/40">
                TROVEXA
              </div>
            )}
          </div>
        </div>

        <div>
          <p className="eyebrow">{item.category.name}</p>
          <h1 className="mt-2 font-display text-3xl font-semibold tracking-tight sm:text-4xl">
            {item.name}
          </h1>
          <p className="mt-4 text-2xl font-semibold text-brand-700">${item.price}</p>
          <p className="mt-2 text-sm text-ink/60">
            {item.review_count > 0
              ? `${item.avg_rating.toFixed(1)} out of 5 · ${item.review_count} review${
                  item.review_count === 1 ? "" : "s"
                }`
              : "No reviews yet"}
          </p>
          <p className="mt-6 leading-relaxed text-ink/75">{item.description}</p>
          <p className="mt-4 text-sm font-medium text-ink/70">
            {item.stock > 0 ? `${item.stock} in stock` : "Out of stock"}
          </p>

          <div className="mt-6 flex flex-wrap items-center gap-3">
            <button
              type="button"
              className="btn-primary"
              onClick={handleAddToCart}
              disabled={item.stock <= 0 || addToCart.isPending}
            >
              {addToCart.isPending ? "Adding…" : "Add to cart"}
            </button>
            <Link to="/cart" className="btn-secondary">
              View cart
            </Link>
          </div>

          {feedback ? (
            feedback.error ? (
              <div className="mt-4">
                <ErrorBanner message={feedback.text} />
              </div>
            ) : (
              <p className="mt-4 text-sm font-medium text-brand-700">{feedback.text}</p>
            )
          ) : null}
        </div>
      </div>

      <section className="mt-16 border-t border-ink/10 pt-10">
        <h2 className="font-display text-2xl font-semibold">Reviews</h2>

        {reviews.isPending ? <Spinner label="Loading reviews…" /> : null}
        {reviews.isError ? (
          <div className="mt-4">
            <ErrorBanner message={errorMessage(reviews.error, "Unable to load reviews")} />
          </div>
        ) : null}

        {reviews.data && reviews.data.items.length === 0 ? (
          <p className="mt-4 text-sm text-ink/60">No reviews yet. Be the first.</p>
        ) : null}

        {reviews.data && reviews.data.items.length > 0 ? (
          <ul className="mt-6 space-y-4">
            {reviews.data.items.map((review) => (
              <li key={review.id} className="card p-5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p className="font-medium">
                    {review.title ?? "Review by"} · {review.rating}/5
                  </p>
                  <p className="text-xs text-ink/50">{review.reviewer}</p>
                </div>
                <p className="mt-2 text-sm leading-relaxed text-ink/75">{review.body}</p>
              </li>
            ))}
          </ul>
        ) : null}

        {user ? (
          <form className="card mt-8 space-y-4 p-6" onSubmit={handleReview}>
            <h3 className="text-lg font-semibold">Write a review</h3>
            {createReview.isError ? (
              <ErrorBanner
                message={errorMessage(createReview.error, "Unable to submit your review")}
              />
            ) : null}
            {createReview.isSuccess ? (
              <p className="text-sm font-medium text-brand-700">Thanks — your review is live.</p>
            ) : null}
            <label className="block text-sm font-medium">
              Rating
              <select className="field mt-1.5" name="rating" defaultValue="5">
                {[5, 4, 3, 2, 1].map((rating) => (
                  <option key={rating} value={rating}>
                    {rating} star{rating === 1 ? "" : "s"}
                  </option>
                ))}
              </select>
            </label>
            <label className="block text-sm font-medium">
              Title
              <input className="field mt-1.5" type="text" name="title" maxLength={120} />
            </label>
            <label className="block text-sm font-medium">
              Review
              <textarea className="field mt-1.5 min-h-[120px]" name="body" maxLength={5000} required />
            </label>
            <button className="btn-primary" type="submit" disabled={createReview.isPending}>
              {createReview.isPending ? "Submitting…" : "Submit review"}
            </button>
          </form>
        ) : (
          <p className="mt-6 text-sm text-ink/60">
            <Link to={`/login?next=/products/${productId}`} className="font-semibold text-brand-700 hover:underline">
              Sign in
            </Link>{" "}
            to write a review.
          </p>
        )}
      </section>
    </section>
  );
}
