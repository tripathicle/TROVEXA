import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";

import ErrorBanner from "../components/ErrorBanner";
import { errorMessage } from "../lib/api";
import { useAuth } from "../lib/auth";

export default function Register() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setSubmitting(true);
    const form = new FormData(event.currentTarget);

    try {
      await register(
        String(form.get("email") ?? ""),
        String(form.get("password") ?? ""),
        String(form.get("full_name") ?? ""),
      );
      navigate("/products", { replace: true });
    } catch (err) {
      setError(errorMessage(err, "Unable to create your account"));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section className="mx-auto flex w-full max-w-md flex-col px-4 py-16 sm:px-6">
      <p className="eyebrow">New account</p>
      <h1 className="mt-2 font-display text-3xl font-semibold tracking-tight">
        Join TROVEXA
      </h1>
      <p className="mt-2 text-sm text-ink/65">
        Accounts are created with the customer role. Admin access is assigned separately.
      </p>

      <form className="card mt-8 space-y-4 p-6" onSubmit={handleSubmit}>
        {error ? <ErrorBanner message={error} /> : null}
        <label className="block text-sm font-medium">
          Full name
          <input className="field mt-1.5" type="text" name="full_name" autoComplete="name" required />
        </label>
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
            autoComplete="new-password"
            minLength={12}
            required
          />
          <span className="mt-1 block text-xs font-normal text-ink/50">
            At least 12 characters with a mix of letters, numbers, and symbols.
          </span>
        </label>
        <button className="btn-primary w-full" type="submit" disabled={submitting}>
          {submitting ? "Creating account…" : "Create account"}
        </button>
      </form>

      <p className="mt-5 text-sm text-ink/65">
        Already have an account?{" "}
        <Link to="/login" className="font-semibold text-brand-700 hover:underline">
          Sign in
        </Link>
      </p>
    </section>
  );
}
