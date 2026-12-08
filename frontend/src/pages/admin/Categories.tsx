import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";

import ErrorBanner from "../../components/ErrorBanner";
import Spinner from "../../components/Spinner";
import { api, errorMessage } from "../../lib/api";
import type { Category } from "../../lib/types";

function CategoryRow({ category }: { category: Category }) {
  const queryClient = useQueryClient();
  const [name, setName] = useState(category.name);
  const [slug, setSlug] = useState(category.slug);

  const invalidate = () => queryClient.invalidateQueries({ queryKey: ["categories"] });

  const save = useMutation({
    mutationFn: async () => {
      await api.put(`/categories/${category.id}`, { name, slug, description: null });
    },
    onSuccess: invalidate,
  });

  const remove = useMutation({
    mutationFn: async () => {
      await api.delete(`/categories/${category.id}`);
    },
    onSuccess: invalidate,
  });

  return (
    <tr className="border-b border-ink/5 last:border-0">
      <td className="px-4 py-3">
        <input
          className="field py-1.5"
          aria-label={`Name for ${category.name}`}
          value={name}
          onChange={(event) => setName(event.target.value)}
        />
      </td>
      <td className="px-4 py-3">
        <input
          className="field py-1.5"
          aria-label={`Slug for ${category.slug}`}
          value={slug}
          onChange={(event) => setSlug(event.target.value)}
        />
      </td>
      <td className="px-4 py-3 text-right">
        <button
          type="button"
          className="btn-secondary px-3 py-1.5"
          onClick={() => save.mutate()}
          disabled={save.isPending}
        >
          Save
        </button>
        <button
          type="button"
          className="ml-3 text-sm font-medium text-red-600 hover:underline"
          aria-label={`Delete ${category.name}`}
          onClick={() => remove.mutate()}
          disabled={remove.isPending}
        >
          Delete
        </button>
        {save.isError || remove.isError ? (
          <p className="mt-1 text-xs text-red-600">
            {errorMessage(save.error ?? remove.error, "Unable to update category")}
          </p>
        ) : null}
      </td>
    </tr>
  );
}

export default function AdminCategories() {
  const queryClient = useQueryClient();
  const [form, setForm] = useState({ name: "", slug: "", description: "" });

  const categories = useQuery({
    queryKey: ["categories"],
    queryFn: async () => (await api.get<Category[]>("/categories")).data,
  });

  const create = useMutation({
    mutationFn: async (payload: { name: string; slug: string; description: string | null }) => {
      await api.post("/categories", payload);
    },
    onSuccess: () => {
      setForm({ name: "", slug: "", description: "" });
      void queryClient.invalidateQueries({ queryKey: ["categories"] });
    },
  });

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    create.mutate({
      name: form.name,
      slug: form.slug,
      description: form.description.trim() || null,
    });
  }

  return (
    <div>
      <h1 className="font-display text-2xl font-semibold tracking-tight">Categories</h1>
      <p className="mt-2 text-ink/70">
        Categories referenced by products cannot be deleted.
      </p>

      {categories.isPending ? <Spinner label="Loading categories…" /> : null}
      {categories.isError ? (
        <ErrorBanner message={errorMessage(categories.error, "Unable to load categories")} />
      ) : null}

      {categories.data ? (
        <div className="card mt-6 overflow-x-auto">
          <table className="w-full min-w-[32rem] text-left text-sm">
            <thead className="border-b border-ink/10 text-ink/60">
              <tr>
                <th className="px-4 py-3 font-medium">Name</th>
                <th className="px-4 py-3 font-medium">Slug</th>
                <th className="px-4 py-3 text-right font-medium">Actions</th>
              </tr>
            </thead>
            <tbody>
              {categories.data.length === 0 ? (
                <tr>
                  <td className="px-4 py-3 text-ink/60" colSpan={3}>
                    No categories yet.
                  </td>
                </tr>
              ) : null}
              {categories.data.map((category) => (
                <CategoryRow key={category.id} category={category} />
              ))}
            </tbody>
          </table>
        </div>
      ) : null}

      <form className="card mt-4 grid gap-4 p-6 sm:grid-cols-2" onSubmit={handleSubmit}>
        <h2 className="text-lg font-semibold sm:col-span-2">New category</h2>
        {create.isError ? (
          <div className="sm:col-span-2">
            <ErrorBanner message={errorMessage(create.error, "Unable to create category")} />
          </div>
        ) : null}
        <label className="block text-sm font-medium">
          Category name
          <input
            className="field mt-1.5"
            value={form.name}
            onChange={(event) => setForm({ ...form, name: event.target.value })}
            required
          />
        </label>
        <label className="block text-sm font-medium">
          Category slug
          <input
            className="field mt-1.5"
            value={form.slug}
            onChange={(event) => setForm({ ...form, slug: event.target.value })}
            pattern="[a-z0-9]+(-[a-z0-9]+)*"
            required
          />
        </label>
        <label className="block text-sm font-medium sm:col-span-2">
          Category description
          <input
            className="field mt-1.5"
            value={form.description}
            onChange={(event) => setForm({ ...form, description: event.target.value })}
          />
        </label>
        <div className="sm:col-span-2">
          <button className="btn-primary" type="submit" disabled={create.isPending}>
            {create.isPending ? "Creating…" : "Create category"}
          </button>
        </div>
      </form>
    </div>
  );
}
