export interface LabResult {
  status: number;
  data: unknown;
}

export async function toResult(
  request: () => Promise<{ status: number; data: unknown }>,
): Promise<LabResult> {
  try {
    const response = await request();
    return { status: response.status, data: response.data };
  } catch (error) {
    const response = (
      error as { response?: { status?: number; data?: unknown } }
    ).response;
    return { status: response?.status ?? 0, data: response?.data ?? "Network error" };
  }
}

export default function ResponseViewer({ result }: { result: LabResult }) {
  return (
    <div className="mt-4 rounded-xl border border-ink/10 bg-paper p-3">
      <p className="text-xs font-semibold uppercase tracking-wide text-ink/60">
        {result.status === 0 ? "Network error" : `Status ${result.status}`}
      </p>
      <pre className="mt-2 max-h-64 overflow-auto whitespace-pre-wrap break-words text-xs text-ink/80">
        {typeof result.data === "string"
          ? result.data
          : JSON.stringify(result.data, null, 2)}
      </pre>
    </div>
  );
}
