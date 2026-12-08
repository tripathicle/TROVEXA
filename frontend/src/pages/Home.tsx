import { Link } from "react-router-dom";

const categories = [
  { name: "Audio", slug: "audio", blurb: "Headphones, speakers, and quiet focus." },
  { name: "Computing", slug: "computing", blurb: "Keyboards, mice, and clear displays." },
  { name: "Home & Kitchen", slug: "home", blurb: "Small objects, better routines." },
  { name: "Fitness", slug: "fitness", blurb: "Training and recovery gear." },
];

export default function Home() {
  return (
    <>
      <section className="relative overflow-hidden border-b border-ink/10">
        <div className="pointer-events-none absolute -right-24 -top-24 h-72 w-72 rounded-full bg-brand-200/50 blur-3xl" />
        <div className="mx-auto grid max-w-6xl gap-12 px-4 py-16 sm:px-6 lg:grid-cols-[1.05fr_0.95fr] lg:items-center lg:py-24">
          <div>
            <p className="eyebrow">Everyday carry, rethought</p>
            <h1 className="mt-4 font-display text-4xl font-semibold leading-[1.08] tracking-tight sm:text-5xl lg:text-6xl">
              Considered gear for everyday performance.
            </h1>
            <p className="mt-5 max-w-xl text-lg leading-relaxed text-ink/70">
              TROVEXA is a working storefront built to exercise real authentication, cart,
              checkout, admin, and security controls — not a mock-up.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link to="/products" className="btn-primary">
                Browse the catalogue
              </Link>
              <Link to="/register" className="btn-secondary">
                Create an account
              </Link>
            </div>
            <dl className="mt-10 grid max-w-lg grid-cols-3 gap-4 border-t border-ink/10 pt-6">
              <div>
                <dt className="text-xs uppercase tracking-wide text-ink/50">Catalogue</dt>
                <dd className="mt-1 text-sm font-medium">Live inventory</dd>
              </div>
              <div>
                <dt className="text-xs uppercase tracking-wide text-ink/50">Checkout</dt>
                <dd className="mt-1 text-sm font-medium">Transactional</dd>
              </div>
              <div>
                <dt className="text-xs uppercase tracking-wide text-ink/50">Access</dt>
                <dd className="mt-1 text-sm font-medium">Role-based</dd>
              </div>
            </dl>
          </div>

          <div className="relative">
            <div className="card relative overflow-hidden p-6 sm:p-8">
              <div className="absolute -right-10 -top-10 h-40 w-40 rounded-full bg-ember-400/20 blur-2xl" />
              <p className="eyebrow">The desk edit</p>
              <h2 className="mt-2 font-display text-2xl font-semibold">
                Objects that make a place feel intentional.
              </h2>
              <div className="mt-6 grid grid-cols-2 gap-3">
                <div className="rounded-2xl bg-brand-700 p-4 text-white">
                  <p className="text-xs uppercase tracking-wide text-white/60">Audio</p>
                  <p className="mt-10 text-lg font-medium">Quiet hours, solved.</p>
                </div>
                <div className="rounded-2xl bg-ember-400/90 p-4 text-ink">
                  <p className="text-xs uppercase tracking-wide text-ink/50">Computing</p>
                  <p className="mt-10 text-lg font-medium">A calmer surface.</p>
                </div>
                <div className="rounded-2xl border border-ink/10 bg-paper p-4">
                  <p className="text-xs uppercase tracking-wide text-ink/50">Home</p>
                  <p className="mt-10 text-lg font-medium">Pack once, well.</p>
                </div>
                <div className="rounded-2xl border border-ink/10 bg-white p-4">
                  <p className="text-xs uppercase tracking-wide text-ink/50">Fitness</p>
                  <p className="mt-10 text-lg font-medium">Rituals, made easy.</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-4 py-14 sm:px-6">
        <div className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <p className="eyebrow">Shop by category</p>
            <h2 className="mt-1 font-display text-2xl font-semibold sm:text-3xl">
              Four departments, one considered catalogue.
            </h2>
          </div>
          <Link to="/products" className="text-sm font-semibold text-brand-700 hover:underline">
            View everything
          </Link>
        </div>
        <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {categories.map((category) => (
            <Link
              key={category.slug}
              to={`/products?category=${category.slug}`}
              className="card group p-5 transition hover:-translate-y-0.5 hover:border-brand-300"
            >
              <p className="text-lg font-semibold">{category.name}</p>
              <p className="mt-1 text-sm text-ink/60">{category.blurb}</p>
              <p className="mt-6 text-sm font-semibold text-brand-700 group-hover:underline">
                Browse {category.name.toLowerCase()}
              </p>
            </Link>
          ))}
        </div>
      </section>

      <section className="border-t border-ink/10 bg-white/60">
        <div className="mx-auto grid max-w-6xl gap-6 px-4 py-14 sm:px-6 lg:grid-cols-3">
          <div>
            <p className="eyebrow">Real flows</p>
            <h2 className="mt-2 font-display text-2xl font-semibold">
              A storefront you can test end to end.
            </h2>
            <p className="mt-3 text-sm leading-relaxed text-ink/65">
              Every page is backed by the same API you can probe from the Security Lab. The app is
              deliberately honest: no fake findings, no canned scan results.
            </p>
          </div>
          <div className="card p-5">
            <p className="text-sm font-semibold">Customer</p>
            <p className="mt-2 text-sm text-ink/65">
              Register, browse, search, cart, checkout, review, and track orders.
            </p>
          </div>
          <div className="card p-5">
            <p className="text-sm font-semibold">Admin</p>
            <p className="mt-2 text-sm text-ink/65">
              Manage products, categories, inventory, and order status with server-side RBAC.
            </p>
          </div>
        </div>
      </section>
    </>
  );
}
