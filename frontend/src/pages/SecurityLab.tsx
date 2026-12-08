import SecurityLabPanel from "../components/lab/SecurityLabPanel";

export default function SecurityLab() {
  return (
    <section className="mx-auto w-full max-w-6xl px-4 py-14 sm:px-6">
      <p className="eyebrow">Controlled testing</p>
      <h1 className="mt-2 font-display text-3xl font-semibold tracking-tight sm:text-4xl">
        Security Lab
      </h1>
      <p className="mt-3 max-w-2xl text-ink/70">
        Safe fixtures for input handling, authorization, tokens, validation, and WAF
        behaviour. Lab endpoints are disabled outside development or isolated staging.
      </p>
      <div className="mt-8">
        <SecurityLabPanel />
      </div>
    </section>
  );
}
