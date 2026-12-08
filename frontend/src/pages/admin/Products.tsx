import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";

import ErrorBanner from "../../components/ErrorBanner";
import Spinner from "../../components/Spinner";
import { api, errorMessage } from "../../lib/api";
import type { ProductListResponse } from "../../lib/types";

export default function AdminProducts() {
  const queryClient = useQueryClient();

  const products = useQuery({
    queryKey: ["admin", "products"],
    queryFn: async () =>
      (
        await api.get<ProductListResponse>("/products", {
          params: { page_size: 100, sort: "name" },
        })
      ).data,
  });

  const remove = useMutation({
    mutationFn: async (id: number) => {
      await api.delete(`/products/${id}`);
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin", "products"] }),
  });

  return (
    <div>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-semibold tracking-tight">Products</h1>
          <p className="mt-2 text-ink/70">Create, edit, delete, and restock catalogue items.</p>
        </div>
        <Link to="/admin/products/new" className="btn-primary px-4 py-2">
          New product
        </Link>
      </div>

      {products.isPending ? <Spinner label="Loading products…" /> : null}
      {products.isError ? (
        <ErrorBanner message={errorMessage(products.error, "Unable to load products")} />
      ) : null}
      {remove.isError ? (
        <ErrorBanner message={errorMessage(remove.error, "Unable to delete product")} />
      ) : null}

      {products.data && products.data.items.length === 0 ? (
        <p className="card mt-6 p-6 text-sm text-ink/60">No products yet.</p>
      ) : null}

      {products.data && products.data.items.length > 0 ? (
        <div className="card mt-6 overflow-x-auto">
          <table className="w-full min-w-[36rem] text-left text-sm">
            <thead className="border-b border-ink/10 text-ink/60">
              <tr>
                <th className="px-4 py-3 font-medium">Name</th>
                <th className="px-4 py-3 font-medium">Category</th>
                <th className="px-4 py-3 font-medium">Price</th>
                <th className="px-4 py-3 text-right font-medium">Actions</th>
              </tr>
            </thead>
            <tbody>
              {products.data.items.map((product) => (
                <tr key={product.id} className="border-b border-ink/5 last:border-0">
                  <td className="px-4 py-3">
                    <p className="font-medium">{product.name}</p>
                    <p className="text-xs text-ink/50">{product.slug}</p>
                  </td>
                  <td className="px-4 py-3">{product.category.name}</td>
                  <td className="px-4 py-3">${product.price}</td>
                  <td className="px-4 py-3 text-right">
                    <Link
                      to={`/admin/products/${product.id}/edit`}
                      className="font-medium text-brand-700 hover:underline"
                    >
                      Edit
                    </Link>
                    <button
                      type="button"
                      className="ml-3 font-medium text-red-600 hover:underline"
                      aria-label={`Delete ${product.name}`}
                      onClick={() => remove.mutate(product.id)}
                      disabled={remove.isPending}
                    >
                      Delete
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </div>
  );
}
