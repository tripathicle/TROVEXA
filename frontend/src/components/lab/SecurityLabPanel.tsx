import { useQuery } from "@tanstack/react-query";
import { useState } from "react";

import ErrorBanner from "../ErrorBanner";
import Spinner from "../Spinner";
import { api, errorMessage } from "../../lib/api";
import LabCard from "./LabCard";
import WafLabPanel from "./WafLabPanel";
import { toResult } from "./ResponseViewer";

const SQLI = "' OR '1'='1";
const XSS = "<script>alert(1)</script>";
const INVALID = '{"email":"nope","quantity":99}';

function isDisabled(error: unknown): boolean {
  return (error as { response?: { status?: number } })?.response?.status === 404;
}

export default function SecurityLabPanel() {
  const [tab, setTab] = useState<"app" | "waf">("app");

  const info = useQuery({
    queryKey: ["security-lab", "info"],
    retry: false,
    queryFn: async () => (await api.get("/security-lab/info")).data,
  });

  const fixtures = [
    {
      id: "sqli",
      title: "SQL injection probe",
      description: "Injection payload is bound as a query parameter; it matches no rows.",
      input: SQLI,
      run: () => toResult(() => api.get("/security-lab/sqli", { params: { q: SQLI } })),
    },
    {
      id: "xss-reflect",
      title: "Reflected XSS",
      description: "The payload is HTML-escaped and returned as JSON, never rendered.",
      input: XSS,
      run: () => toResult(() => api.get("/security-lab/xss/reflect", { params: { q: XSS } })),
    },
    {
      id: "jwt",
      title: "JWT inspection",
      description: "A fake token is decoded; tampered or expired tokens report invalid.",
      input: "demo.header.signature",
      run: () => toResult(() => api.post("/security-lab/jwt/inspect", { token: "demo.header.signature" })),
    },
    {
      id: "idor",
      title: "Object ownership (IDOR)",
      description: "Items are scoped to the caller; anonymous requests are rejected.",
      input: "GET /api/security-lab/idor/items",
      run: () => toResult(() => api.get("/security-lab/idor/items")),
    },
    {
      id: "validate",
      title: "Input validation",
      description: "Pydantic rejects an invalid email and out-of-range quantity.",
      input: INVALID,
      run: () =>
        toResult(() =>
          api.post("/security-lab/validate", { email: "nope", quantity: 99 }),
        ),
    },
  ];

  if (info.isPending) {
    return <Spinner label="Checking lab availability…" />;
  }

  if (info.isError) {
    if (isDisabled(info.error)) {
      return (
        <div className="card p-6">
          <p className="font-medium">Security Lab is disabled in this environment.</p>
          <p className="mt-1 text-sm text-ink/60">
            Set ENABLE_SECURITY_LAB=true outside production to enable it.
          </p>
        </div>
      );
    }
    return <ErrorBanner message={errorMessage(info.error, "Unable to reach the lab")} />;
  }

  return (
    <div>
      <div className="rounded-xl border border-brand-200 bg-brand-50 px-4 py-3 text-sm text-brand-900">
        Safe fixtures. No payloads are executed. Results are actual responses.
      </div>

      <div className="mt-6 flex gap-2" role="tablist">
        <button
          type="button"
          role="tab"
          aria-selected={tab === "app"}
          className={tab === "app" ? "btn-primary px-4 py-2" : "btn-secondary px-4 py-2"}
          onClick={() => setTab("app")}
        >
          Application Lab
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={tab === "waf"}
          className={tab === "waf" ? "btn-primary px-4 py-2" : "btn-secondary px-4 py-2"}
          onClick={() => setTab("waf")}
        >
          WAF Lab
        </button>
      </div>

      {tab === "app" ? (
        <div className="mt-6 grid gap-4 lg:grid-cols-2">
          {fixtures.map((fixture) => (
            <LabCard
              key={fixture.id}
              title={fixture.title}
              description={fixture.description}
              input={fixture.input}
              onRun={fixture.run}
            />
          ))}
        </div>
      ) : (
        <WafLabPanel />
      )}
    </div>
  );
}
