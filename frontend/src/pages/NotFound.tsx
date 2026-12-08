import { Link } from "react-router-dom";

export default function NotFound() {
  return (
    <section className="mx-auto flex max-w-xl flex-col items-start px-4 py-24 sm:px-6">
      <p className="eyebrow">404</p>
      <h1 className="mt-2 font-display text-3xl font-semibold">That page does not exist.</h1>
      <p className="mt-2 text-ink/65">The link may be old, or the address may be mistyped.</p>
      <Link to="/" className="btn-primary mt-6">
        Return home
      </Link>
    </section>
  );
}
