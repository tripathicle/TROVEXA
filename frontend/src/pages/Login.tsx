import { useState, type FormEvent } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";

import ErrorBanner from "../components/ErrorBanner";
import { errorMessage } from "../lib/api";
import { useAuth } from "../lib/auth";

function safeNext(value: string | null): string {
  return value && value.startsWith("/") && !value.startsWith("//") ? value : "/products";
}

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setSubmitting(true);
    const form = new FormData(event.currentTarget);

    try {
      await login(String(form.get("email") ?? ""), String(form.get("password") ?? ""));
      navigate(safeNext(params.get("next")), { replace: true });
    } catch (err) {
      setError(errorMessage(err, "Unable to sign in"));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section className="mx-auto flex w-full max-w-md flex-col px-4 py-16 sm:px-6">
      <p className="eyebrow">Welcome back</p>
      <h1 className="mt-2 font-display text-3xl font-semibold tracking-tight">Sign in</h1>
      <p className="mt-2 text-sm text-ink/65">
        Use your TROVEXA account. Authentication is enforced by the API.
      </p>

      <form className="card mt-8 space-y-4 p-6" onSubmit={handleSubmit}>
        {error ? <ErrorBanner message={error} /> : null}
        <label className="block text-sm font-medium">
          Email
          <input className="field mt-1.5" type="email" name="email" autoComplete="email" required />
        </label>
        <label className="block text-sm font-medium">
          Password
          <input
            className="field mt-1.5"
            type="password"
            name="password"
            autoComplete="current-password"
            required
          />
        </label>
        <button className="btn-primary w-full" type="submit" disabled={submitting}>
          {submitting ? "Signing in…" : "Sign in"}
        </button>
      </form>

      <p className="mt-5 text-sm text-ink/65">
        New here?{" "}
        <Link to="/register" className="font-semibold text-brand-700 hover:underline">
          Create an account
        </Link>
      </p>
    </section>
  );
}
