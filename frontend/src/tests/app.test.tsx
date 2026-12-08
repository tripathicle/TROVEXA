import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";

import App from "../App";
import { AuthProvider } from "../lib/auth";

const apiMocks = vi.hoisted(() => ({
  get: vi.fn(),
  post: vi.fn(),
  setToken: vi.fn(),
}));

vi.mock("../lib/api", () => ({
  api: { get: apiMocks.get, post: apiMocks.post },
  tokenStore: { get: () => null, set: apiMocks.setToken },
  errorMessage: (_error: unknown, fallback = "Something went wrong") => fallback,
}));

beforeEach(() => {
  apiMocks.get.mockReset().mockRejectedValue(new Error("offline"));
  apiMocks.post.mockReset().mockRejectedValue(new Error("offline"));
  apiMocks.setToken.mockReset();
});

describe("App shell", () => {
  it("renders the TROVEXA brand and home hero", async () => {
    const client = new QueryClient({
      defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
    });

    render(
      <QueryClientProvider client={client}>
        <MemoryRouter>
          <AuthProvider>
            <App />
          </AuthProvider>
        </MemoryRouter>
      </QueryClientProvider>,
    );

    await waitFor(() => expect(apiMocks.setToken).toHaveBeenCalledWith(null));
    expect(screen.getAllByText(/TROVEXA/i).length).toBeGreaterThan(0);
    expect(screen.getByRole("heading", { name: /everyday performance/i })).toBeInTheDocument();
  });
});
