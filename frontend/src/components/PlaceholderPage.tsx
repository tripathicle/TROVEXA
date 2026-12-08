import type { ReactNode } from "react";

interface PlaceholderPageProps {
  eyebrow: string;
  title: string;
  description: string;
  phase: string;
  children?: ReactNode;
}

export default function PlaceholderPage({
  eyebrow,
  title,
  description,
  phase,
  children,
}: PlaceholderPageProps) {
  return (
    <section className="mx-auto w-full max-w-6xl px-4 py-14 sm:px-6">
      <p className="eyebrow">{eyebrow}</p>
      <h1 className="mt-2 font-display text-3xl font-semibold tracking-tight sm:text-4xl">
        {title}
      </h1>
      <p className="mt-3 max-w-2xl text-ink/70">{description}</p>
      <div className="mt-8 card p-6">
        <p className="text-sm font-medium text-ink/60">
          This view is wired into the router and will become functional in {phase}. No results are
          fabricated before then.
        </p>
        {children}
      </div>
    </section>
  );
}
