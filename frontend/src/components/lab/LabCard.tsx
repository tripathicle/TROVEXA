import { useState } from "react";

import ResponseViewer, { type LabResult } from "./ResponseViewer";

export default function LabCard({
  title,
  description,
  input,
  onRun,
}: {
  title: string;
  description: string;
  input: string;
  onRun: () => Promise<LabResult>;
}) {
  const [result, setResult] = useState<LabResult | null>(null);
  const [running, setRunning] = useState(false);

  async function run() {
    setRunning(true);
    try {
      setResult(await onRun());
    } finally {
      setRunning(false);
    }
  }

  return (
    <article className="card p-5">
      <h3 className="text-lg font-semibold">{title}</h3>
      <p className="mt-1 text-sm text-ink/70">{description}</p>
      <code className="mt-3 block overflow-x-auto rounded-lg bg-ink/5 px-3 py-2 text-xs">
        {input}
      </code>
      <button
        type="button"
        className="btn-secondary mt-4 px-4 py-2"
        onClick={() => void run()}
        disabled={running}
        aria-label={`Run ${title}`}
      >
        {running ? "Running…" : "Run"}
      </button>
      {result ? <ResponseViewer result={result} /> : null}
    </article>
  );
}
