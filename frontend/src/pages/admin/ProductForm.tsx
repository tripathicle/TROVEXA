import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import ErrorBanner from "../../components/ErrorBanner";
import Spinner from "../../components/Spinner";
import { api, errorMessage } from "../../lib/api";
import type { Category, ProductDetail } from "../../lib/types";

const emptyForm = {
  name: "",
  slug: "",
  category_id: "",
  description: "",
  price: "",
  image_url: "",
  stock: "0",
};

export default function AdminProductForm() {
  const { id } = useParams();
  const productId = id ? Number(id) : null;
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [form, setForm] = useState(emptyForm);

  const categories = useQuery({
    queryKey: ["categories"],
    queryFn: async () => (await api.get<Category[]>("/categories")).data,
  });

  const product = useQuery({
    queryKey: ["admin", "product", productId],
    enabled: productId !== null,
    queryFn: async () => (await api.get<ProductDetail>(`/products/${productId}`)).data,
  });

  useEffect(() => {
    if (!product.data) {
      return;
    }
    setForm({
      name: product.data.name,
      slug: product.data.slug,
      category_id: String(product.data.category.id),
      description: product.data.description,
      price: product.data.price,
      image_url: product.data.image_url ?? "",
      stock: String(product.data.stock),
    });
  }, [product.data]);

  const save = useMutation({
    mutationFn: async (payload: Record<string, unknown>) => {
      if (productId !== null) {
        return (await api.put(`/products/${productId}`, payload)).data;
      }
      return (await api.post("/products", payload)).data;
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["admin", "products"] });
      navigate("/admin/products");
    },
  });

  function update(field: keyof typeof emptyForm, value: string) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    save.mutate({
      name: form.name,
      slug: form.slug,
      category_id: Number(form.category_id),
      description: form.description,
      price: form.price,
      image_url: form.image_url.trim() || null,
      stock: Number(form.stock),
    });
  }

  if (productId !== null && product.isPending) {
    return <Spinner label="Loading product…" />;
  }

  return (
    <div>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-semibold tracking-tight">
            {productId !== null ? `Edit product #${productId}` : "New product"}
          </h1>
          <p className="mt-2 text-ink/70">All fields are validated by the API.</p>
        </div>
        <Link to="/admin/products" className="btn-secondary px-4 py-2">
          Back to products
        </Link>
      </div>

      {product.isError ? (
        <ErrorBanner message={errorMessage(product.error, "Unable to load product")} />
      ) : null}
      {categories.isError ? (
        <ErrorBanner message={errorMessage(categories.error, "Unable to load categories")} />
      ) : null}

      <form className="card mt-6 grid gap-4 p-6 sm:grid-cols-2" onSubmit={handleSubmit}>
        {save.isError ? (
          <div className="sm:col-span-2">
            <ErrorBanner message={errorMessage(save.error, "Unable to save product")} />
          </div>
        ) : null}

        <label className="block text-sm font-medium">
          Name
          <input
            className="field mt-1.5"
            value={form.name}
            onChange={(event) => update("name", event.target.value)}
            required
          />
        </label>
        <label className="block text-sm font-medium">
          Slug
          <input
            className="field mt-1.5"
            value={form.slug}
            onChange={(event) => update("slug", event.target.value)}
            pattern="[a-z0-9]+(-[a-z0-9]+)*"
            required
          />
        </label>
        <label className="block text-sm font-medium">
          Category
          <select
            className="field mt-1.5"
            value={form.category_id}
            onChange={(event) => update("category_id", event.target.value)}
            required
          >
            <option value="">Select a category</option>
            {categories.data?.map((category) => (
              <option key={category.id} value={category.id}>
                {category.name}
              </option>
            ))}
          </select>
        </label>
        <label className="block text-sm font-medium">
          Price
          <input
            className="field mt-1.5"
            type="number"
            min="0"
            step="0.01"
            value={form.price}
            onChange={(event) => update("price", event.target.value)}
            required
          />
        </label>
        <label className="block text-sm font-medium">
          Stock
          <input
            className="field mt-1.5"
            type="number"
            min="0"
            value={form.stock}
            onChange={(event) => update("stock", event.target.value)}
            required
          />
        </label>
        <label className="block text-sm font-medium">
          Image URL
          <input
            className="field mt-1.5"
            value={form.image_url}
            onChange={(event) => update("image_url", event.target.value)}
          />
        </label>
        <label className="block text-sm font-medium sm:col-span-2">
          Description
          <textarea
            className="field mt-1.5 min-h-24"
            value={form.description}
            onChange={(event) => update("description", event.target.value)}
          />
        </label>
        <div className="sm:col-span-2">
          <button className="btn-primary" type="submit" disabled={save.isPending}>
            {save.isPending ? "Saving…" : "Save product"}
          </button>
        </div>
      </form>
    </div>
  );
}
