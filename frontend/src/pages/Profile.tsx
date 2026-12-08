import { useMutation } from "@tanstack/react-query";
import { useRef, type FormEvent } from "react";

import ErrorBanner from "../components/ErrorBanner";
import { api, errorMessage } from "../lib/api";
import { useAuth } from "../lib/auth";

export default function Profile() {
  const { user } = useAuth();
  const formRef = useRef<HTMLFormElement>(null);

  const changePassword = useMutation({
    mutationFn: async (payload: { current_password: string; new_password: string }) => {
      await api.post("/auth/change-password", payload);
    },
    onSuccess: () => formRef.current?.reset(),
  });

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    changePassword.mutate({
      current_password: String(data.get("current_password") ?? ""),
      new_password: String(data.get("new_password") ?? ""),
    });
  }

  if (!user) {
    return null;
  }

  return (
    <section className="mx-auto w-full max-w-3xl px-4 py-14 sm:px-6">
      <p className="eyebrow">Account</p>
      <h1 className="mt-2 font-display text-3xl font-semibold tracking-tight sm:text-4xl">
        Your profile
      </h1>
      <p className="mt-3 max-w-2xl text-ink/70">
        Profile details and password changes are handled by the authenticated auth API.
      </p>

      <div className="card mt-8 p-6">
        <h2 className="text-lg font-semibold">Details</h2>
        <dl className="mt-4 space-y-3 text-sm">
          <div className="flex items-center justify-between gap-4">
            <dt className="text-ink/60">Full name</dt>
            <dd className="font-medium">{user.full_name}</dd>
          </div>
          <div className="flex items-center justify-between gap-4">
            <dt className="text-ink/60">Email</dt>
            <dd className="font-medium">{user.email}</dd>
          </div>
          <div className="flex items-center justify-between gap-4">
            <dt className="text-ink/60">Role</dt>
            <dd className="font-medium capitalize">{user.role}</dd>
          </div>
        </dl>
      </div>

      <form ref={formRef} className="card mt-4 space-y-4 p-6" onSubmit={handleSubmit}>
        <h2 className="text-lg font-semibold">Change password</h2>
        {changePassword.isError ? (
          <ErrorBanner
            message={errorMessage(changePassword.error, "Unable to change your password")}
          />
        ) : null}
        {changePassword.isSuccess ? (
          <p className="text-sm font-medium text-brand-700">Password changed.</p>
        ) : null}
        <label className="block text-sm font-medium">
          Current password
          <input
            className="field mt-1.5"
            type="password"
            name="current_password"
            autoComplete="current-password"
            required
          />
        </label>
        <label className="block text-sm font-medium">
          New password
          <input
            className="field mt-1.5"
            type="password"
            name="new_password"
            autoComplete="new-password"
            minLength={12}
            required
          />
          <span className="mt-1 block text-xs font-normal text-ink/50">
            At least 12 characters with a mix of letters, numbers, and symbols.
          </span>
        </label>
        <button className="btn-primary" type="submit" disabled={changePassword.isPending}>
          {changePassword.isPending ? "Updating…" : "Change password"}
        </button>
      </form>
    </section>
  );
}
