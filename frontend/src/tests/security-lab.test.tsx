import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";

import SecurityLab from "../pages/SecurityLab";

const mocks = vi.hoisted(() => ({
  get: vi.fn(),
  post: vi.fn(),
}));

vi.mock("../lib/api", () => ({
  api: { get: mocks.get, post: mocks.post },
  errorMessage: (error: unknown, fallback = "Something went wrong") =>
    (error as { response?: { data?: { detail?: string } } })?.response?.data?.detail ??
    fallback,
}));

function renderPage() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  return render(
    <QueryClientProvider client={client}>
      <SecurityLab />
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  mocks.get.mockReset();
  mocks.post.mockReset();
  mocks.get.mockImplementation((url: string) => {
    switch (url) {
      case "/security-lab/info":
        return Promise.resolve({
          data: { fixtures: [{ name: "sqli", description: "Parameterized search" }] },
        });
      case "/security-lab/sqli":
        return Promise.resolve({
          status: 200,
          data: {
            matches: [],
            parameterized: true,
            input: "' OR '1'='1",
            note: "Bound as a parameter.",
          },
        });
      case "/waf-lab/rules":
        return Promise.resolve({
          data: {
            cases: [
              { category: "sqli", payload: "' OR '1'='1", expected: "Blocked by WAF." },
            ],
            note: "Canned test cases, not results.",
          },
        });
      default:
        return Promise.reject(new Error(`Unexpected GET ${url}`));
    }
  });
  mocks.post.mockResolvedValue({
    status: 200,
    data: { category: "sqli", executed: false, request_id: "req-1" },
  });
});

describe("security lab", () => {
  it("renders the safety banner and fixture cards", async () => {
    renderPage();

    expect(
      await screen.findByText(
        "Safe fixtures. No payloads are executed. Results are actual responses.",
      ),
    ).toBeInTheDocument();
    expect(screen.getByText("SQL injection probe")).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: /run sql injection probe/i }),
    ).toBeInTheDocument();
  });

  it("runs a fixture and shows the actual response", async () => {
    renderPage();

    fireEvent.click(
      await screen.findByRole("button", { name: /run sql injection probe/i }),
    );

    expect(await screen.findByText(/status 200/i)).toBeInTheDocument();
    expect(screen.getByText(/"parameterized": true/)).toBeInTheDocument();
    expect(mocks.get).toHaveBeenCalledWith("/security-lab/sqli", {
      params: { q: "' OR '1'='1" },
    });
  });

  it("shows a disabled state when the lab returns 404", async () => {
    mocks.get.mockRejectedValue({ response: { status: 404 } });

    renderPage();

    expect(
      await screen.findByText(/security lab is disabled in this environment/i),
    ).toBeInTheDocument();
    expect(screen.queryByRole("tab", { name: "WAF Lab" })).not.toBeInTheDocument();
  });

  it("sends the custom-block header from the WAF tab", async () => {
    renderPage();

    fireEvent.click(await screen.findByRole("tab", { name: "WAF Lab" }));
    fireEvent.click(await screen.findByRole("button", { name: /run sqli test/i }));

    await waitFor(() =>
      expect(mocks.post).toHaveBeenCalledWith(
        "/waf-lab/payload",
        { category: "sqli", value: "' OR '1'='1" },
        { headers: { "X-TROVEXA-Block": "true" } },
      ),
    );
    expect(await screen.findByText(/status 200/i)).toBeInTheDocument();
  });
});
