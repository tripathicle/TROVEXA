import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import type { ReactElement } from "react";
import { MemoryRouter, useLocation } from "react-router-dom";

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
  errorMessage: (error: unknown, fallback = "Something went wrong") =>
    (error as { response?: { data?: { detail?: string } } })?.response?.data?.detail ??
    fallback,
}));

const category = { id: 1, name: "Audio", slug: "audio" };
const product = {
  id: 1,
  name: "Aurora Wireless Headphones",
  slug: "aurora-wireless-headphones",
  price: "129.99",
  image_url: null,
  category,
};
const detail = {
  ...product,
  description: "Over-ear ANC headphones.",
  stock: 12,
  avg_rating: 4.5,
  review_count: 2,
};
const customer = {
  id: 2,
  email: "customer@trovexa.dev",
  full_name: "Casey Customer",
  role: "customer",
};

function LocationProbe() {
  const location = useLocation();
  return <div data-testid="location">{`${location.pathname}${location.search}`}</div>;
}

function renderRoute(route: string, ui: ReactElement = <App />) {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });

  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[route]}>
        <AuthProvider>
          {ui}
          <LocationProbe />
        </AuthProvider>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  apiMocks.get.mockReset();
  apiMocks.post.mockReset();
  apiMocks.setToken.mockReset();

  apiMocks.get.mockImplementation((url: string) => {
    switch (url) {
      case "/auth/csrf":
        return Promise.resolve({ data: { csrf_token: "csrf-token" } });
      case "/auth/me":
        return Promise.resolve({ data: customer });
      case "/categories":
        return Promise.resolve({ data: [category] });
      case "/products":
        return Promise.resolve({
          data: { items: [product], total: 1, page: 1, page_size: 12 },
        });
      case "/products/1":
        return Promise.resolve({ data: detail });
      case "/products/1/reviews":
        return Promise.resolve({
          data: { items: [], total: 0, page: 1, page_size: 10 },
        });
      default:
        return Promise.reject(new Error(`Unexpected GET ${url}`));
    }
  });

  apiMocks.post.mockImplementation((url: string) => {
    switch (url) {
      case "/auth/refresh":
        return Promise.reject({ response: { status: 401 } });
      case "/auth/login":
        return Promise.resolve({ data: { access_token: "access-token" } });
      case "/cart/items":
        return Promise.resolve({ data: {} });
      default:
        return Promise.reject(new Error(`Unexpected POST ${url}`));
    }
  });
});

describe("catalog and authentication", () => {
  it("renders products returned by the catalog API", async () => {
    renderRoute("/products");

    expect(await screen.findByText("Aurora Wireless Headphones")).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: /^products$/i })).toBeInTheDocument();
    expect(apiMocks.get).toHaveBeenCalledWith(
      "/products",
      expect.objectContaining({ params: expect.objectContaining({ page: 1 }) }),
    );
  });

  it("logs in and redirects to the catalogue", async () => {
    renderRoute("/login");

    fireEvent.change(await screen.findByLabelText(/email/i), {
      target: { value: "customer@trovexa.dev" },
    });
    fireEvent.change(screen.getByLabelText(/password/i), {
      target: { value: "Customer123!Pass" },
    });
    fireEvent.click(screen.getByRole("button", { name: /^sign in$/i }));

    await waitFor(() =>
      expect(screen.getByTestId("location")).toHaveTextContent(/^\/products$/),
    );
    expect(apiMocks.post).toHaveBeenCalledWith("/auth/login", {
      email: "customer@trovexa.dev",
      password: "Customer123!Pass",
    });
  });

  it("asks anonymous visitors to sign in before adding to the cart", async () => {
    renderRoute("/products/1");

    fireEvent.click(await screen.findByRole("button", { name: /add to cart/i }));

    await waitFor(() =>
      expect(screen.getByTestId("location")).toHaveTextContent(
        /^\/login\?next=\/products\/1$/,
      ),
    );
    expect(apiMocks.post).not.toHaveBeenCalledWith("/cart/items", expect.anything());
  });
});
