import { useQuery } from "@tanstack/react-query";
import { useState } from "react";

import ErrorBanner from "../ErrorBanner";
import Spinner from "../Spinner";
import { api, errorMessage } from "../../lib/api";
import ResponseViewer, { type LabResult, toResult } from "./ResponseViewer";

interface WafCase {
  category: string;
  payload: string;
  expected: string;
}

function WafCaseCard({ testCase }: { testCase: WafCase }) {
  const [sendBlock, setSendBlock] = useState(true);
  const [result, setResult] = useState<LabResult | null>(null);
  const [running, setRunning] = useState(false);

  async function run() {
    setRunning(true);
    try {
      setResult(
        await toResult(() =>
          api.post(
            "/waf-lab/payload",
            { category: testCase.category, value: testCase.payload },
            sendBlock ? { headers: { "X-TROVEXA-Block": "true" } } : undefined,
          ),
        ),
      );
    } finally {
      setRunning(false);
    }
  }

  return (
    <article className="card p-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-lg font-semibold capitalize">{testCase.category}</h3>
        <label className="flex items-center gap-2 text-xs text-ink/60">
          <input
            type="checkbox"
            checked={sendBlock}
            onChange={(event) => setSendBlock(event.target.checked)}
          />
          Send X-TROVEXA-Block: true
        </label>
      </div>
      <code className="mt-3 block overflow-x-auto rounded-lg bg-ink/5 px-3 py-2 text-xs">
        {testCase.payload}
      </code>
      <p className="mt-2 text-sm text-ink/70">{testCase.expected}</p>
      <button
        type="button"
        className="btn-secondary mt-4 px-4 py-2"
        onClick={() => void run()}
        disabled={running}
        aria-label={`Run ${testCase.category} test`}
      >
        {running ? "Sending…" : "Send test"}
      </button>
      {result ? <ResponseViewer result={result} /> : null}
    </article>
  );
}

export default function WafLabPanel() {
  const rules = useQuery({
    queryKey: ["waf-lab", "rules"],
    retry: false,
    queryFn: async () =>
      (await api.get("/waf-lab/rules")).data as { cases: WafCase[]; note: string },
  });

  if (rules.isPending) {
    return <Spinner label="Loading WAF test cases…" />;
  }

  if (rules.isError) {
    if ((rules.error as { response?: { status?: number } })?.response?.status === 404) {
      return (
        <div className="card mt-6 p-6">
          <p className="font-medium">WAF Lab is disabled in this environment.</p>
          <p className="mt-1 text-sm text-ink/60">
            Set ENABLE_WAF_LAB=true outside production to enable it.
          </p>
        </div>
      );
    }
    return <ErrorBanner message={errorMessage(rules.error, "Unable to load WAF cases")} />;
  }

  return (
    <div className="mt-6">
      <p className="text-sm text-ink/60">{rules.data.note}</p>
      <div className="mt-4 grid gap-4 lg:grid-cols-2">
        {rules.data.cases.map((testCase) => (
          <WafCaseCard key={testCase.category} testCase={testCase} />
        ))}
      </div>
    </div>
  );
}
