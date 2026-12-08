import { useQuery } from "@tanstack/react-query";
import { useEffect, useState, type FormEvent } from "react";
import { useSearchParams } from "react-router-dom";

import ErrorBanner from "../components/ErrorBanner";
import Pagination from "../components/Pagination";
import ProductCard from "../components/ProductCard";
import Spinner from "../components/Spinner";
import { api, errorMessage } from "../lib/api";
import type { Category, ProductListResponse } from "../lib/types";

const PAGE_SIZE = 12;

const SORT_OPTIONS = [
  { value: "name", label: "Name" },
  { value: "price_asc", label: "Price: low to high" },
  { value: "price_desc", label: "Price: high to low" },
  { value: "newest", label: "Newest" },
] as const;

function positiveInt(value: string | null, fallback = 1): number {
  const parsed = Number(value);
  return Number.isInteger(parsed) && parsed > 0 ? parsed : fallback;
}

export default function Products() {
  const [params, setParams] = useSearchParams();
  const q = params.get("q") ?? "";
  const category = params.get("category") ?? "";
  const sort = params.get("sort") ?? "name";
  const page = positiveInt(params.get("page"));
  const [term, setTerm] = useState(q);

  useEffect(() => {
    setTerm(q);
  }, [q]);

  const categories = useQuery({
    queryKey: ["categories"],
    queryFn: async () => (await api.get<Category[]>("/categories")).data,
  });

  const products = useQuery({
    queryKey: ["products", q, category, sort, page],
    queryFn: async () =>
      (
        await api.get<ProductListResponse>("/products", {
          params: {
            q: q || undefined,
            category: category || undefined,
            sort,
            page,
            page_size: PAGE_SIZE,
          },
        })
      ).data,
  });

  function update(next: Record<string, string | null>, keepPage = false) {
    const updated = new URLSearchParams(params);
    for (const [key, value] of Object.entries(next)) {
      if (value) {
        updated.set(key, value);
      } else {
        updated.delete(key);
      }
    }
    if (!keepPage) {
      updated.delete("page");
    }
    setParams(updated);
  }

  function handleSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    update({ q: term.trim() || null });
  }

  return (
    <section className="mx-auto w-full max-w-6xl px-4 py-14 sm:px-6">
      <p className="eyebrow">Catalogue</p>
      <h1 className="mt-2 font-display text-3xl font-semibold tracking-tight sm:text-4xl">
        Products
      </h1>
      <p className="mt-3 max-w-2xl text-ink/70">
        Search the live catalogue, filter by category, and page through real inventory.
      </p>

      <form
        className="mt-8 grid gap-3 sm:grid-cols-[1fr_auto_auto]"
        onSubmit={handleSearch}
      >
        <input
          className="field"
          type="search"
          value={term}
          onChange={(event) => setTerm(event.target.value)}
          placeholder="Search products"
          aria-label="Search products"
        />
        <select
          className="field sm:w-48"
          aria-label="Category"
          value={category}
          onChange={(event) => update({ category: event.target.value || null })}
        >
          <option value="">All categories</option>
          {categories.data?.map((item) => (
            <option key={item.slug} value={item.slug}>
              {item.name}
            </option>
          ))}
        </select>
        <select
          className="field sm:w-48"
          aria-label="Sort"
          value={sort}
          onChange={(event) => update({ sort: event.target.value })}
        >
          {SORT_OPTIONS.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
        <button className="btn-primary sm:col-start-2" type="submit">
          Search
        </button>
      </form>

      <div className="mt-8">
        {products.isPending ? <Spinner label="Loading products…" /> : null}
        {products.isError ? (
          <ErrorBanner message={errorMessage(products.error, "Unable to load products")} />
        ) : null}
        {products.data && products.data.items.length === 0 ? (
          <p className="card p-6 text-sm text-ink/60">No products match those filters.</p>
        ) : null}
        {products.data && products.data.items.length > 0 ? (
          <>
            <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
              {products.data.items.map((product) => (
                <ProductCard key={product.id} product={product} />
              ))}
            </div>
            <Pagination
              page={products.data.page}
              pageSize={products.data.page_size}
              total={products.data.total}
              onPage={(next) => update({ page: String(next) }, true)}
            />
          </>
        ) : null}
      </div>
    </section>
  );
}
