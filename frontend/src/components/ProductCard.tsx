import { Link } from "react-router-dom";

import type { ProductSummary } from "../lib/types";

export default function ProductCard({ product }: { product: ProductSummary }) {
  return (
    <Link
      to={`/products/${product.id}`}
      className="card group overflow-hidden transition hover:-translate-y-0.5 hover:border-brand-300"
    >
      <div className="aspect-[4/3] overflow-hidden bg-brand-100">
        {product.image_url ? (
          <img
            src={product.image_url}
            alt={product.name}
            className="h-full w-full object-cover"
          />
        ) : (
          <div className="grid h-full place-items-center font-display text-lg font-semibold text-brand-700/40">
            TROVEXA
          </div>
        )}
      </div>
      <div className="p-4">
        <p className="text-xs uppercase tracking-wide text-ink/50">{product.category.name}</p>
        <p className="mt-1 font-medium">{product.name}</p>
        <p className="mt-2 text-sm font-semibold text-brand-700">${product.price}</p>
      </div>
    </Link>
  );
}
