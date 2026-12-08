import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import type { ReactElement } from "react";
import { MemoryRouter, useLocation } from "react-router-dom";

import App from "../App";
import { AuthProvider } from "../lib/auth";

const mocks = vi.hoisted(() => ({
  get: vi.fn(),
  post: vi.fn(),
  patch: vi.fn(),
  delete: vi.fn(),
  setToken: vi.fn(),
  authenticated: true,
}));

vi.mock("../lib/api", () => ({
  api: {
    get: mocks.get,
    post: mocks.post,
    patch: mocks.patch,
    delete: mocks.delete,
  },
  tokenStore: { get: () => null, set: mocks.setToken },
  errorMessage: (error: unknown, fallback = "Something went wrong") =>
    (error as { response?: { data?: { detail?: string } } })?.response?.data?.detail ??
    fallback,
}));

const customer = {
  id: 2,
  email: "customer@trovexa.dev",
  full_name: "Casey Customer",
  role: "customer",
};

const cartItem = {
  id: 10,
  product_id: 1,
  name: "Aurora Wireless Headphones",
  unit_price: "129.99",
  quantity: 1,
  line_total: "129.99",
  stock: 12,
};

const cart = { id: 1, items: [cartItem], subtotal: "129.99" };

const order = {
  id: 42,
  status: "paid",
  total: "129.99",
  shipping_address: "1 Test Street, Testville",
  created_at: "2026-12-04T12:00:00Z",
  items: [
    {
      product_id: 1,
      product_name: "Aurora Wireless Headphones",
      unit_price: "129.99",
      quantity: 1,
      line_total: "129.99",
    },
  ],
};

const unauthorized = { response: { status: 401 } };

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
  mocks.authenticated = true;
  mocks.get.mockReset();
  mocks.post.mockReset();
  mocks.patch.mockReset();
  mocks.delete.mockReset();
  mocks.setToken.mockReset();

  mocks.get.mockImplementation((url: string) => {
    switch (url) {
      case "/auth/csrf":
        return Promise.resolve({ data: { csrf_token: "csrf-token" } });
      case "/auth/me":
        return mocks.authenticated
          ? Promise.resolve({ data: customer })
          : Promise.reject(unauthorized);
      case "/cart":
        return Promise.resolve({ data: cart });
      case "/orders":
        return Promise.resolve({ data: [order] });
      case "/orders/42":
        return Promise.resolve({ data: order });
      default:
        return Promise.reject(new Error(`Unexpected GET ${url}`));
    }
  });

  mocks.post.mockImplementation((url: string) => {
    switch (url) {
      case "/auth/refresh":
        return mocks.authenticated
          ? Promise.resolve({ data: { access_token: "access-token" } })
          : Promise.reject(unauthorized);
      case "/orders":
        return Promise.resolve({ data: order });
      default:
        return Promise.reject(new Error(`Unexpected POST ${url}`));
    }
  });

  mocks.patch.mockResolvedValue({ data: { ...cartItem, quantity: 2, line_total: "259.98" } });
  mocks.delete.mockResolvedValue({ data: null });
});

describe("purchase flow", () => {
  it("updates and removes cart items through the API", async () => {
    renderRoute("/cart");

    expect(await screen.findByText("Aurora Wireless Headphones")).toBeInTheDocument();
    expect(screen.getAllByText("$129.99").length).toBeGreaterThan(0);

    fireEvent.click(screen.getByRole("button", { name: /increase quantity/i }));
    await waitFor(() =>
      expect(mocks.patch).toHaveBeenCalledWith("/cart/items/10", { quantity: 2 }),
    );

    fireEvent.click(screen.getByRole("button", { name: /remove/i }));
    await waitFor(() => expect(mocks.delete).toHaveBeenCalledWith("/cart/items/10"));
  });

  it("checks out and opens the order confirmation", async () => {
    renderRoute("/cart");

    fireEvent.click(await screen.findByRole("link", { name: /checkout/i }));
    await screen.findByRole("heading", { name: /^checkout$/i });

    fireEvent.change(screen.getByLabelText(/shipping address/i), {
      target: { value: "1 Test Street, Testville" },
    });
    fireEvent.click(screen.getByRole("button", { name: /place order/i }));

    await waitFor(() =>
      expect(screen.getByTestId("location")).toHaveTextContent(/^\/orders\/42$/),
    );
    expect(mocks.post).toHaveBeenCalledWith("/orders", {
      shipping_address: "1 Test Street, Testville",
    });
    expect(await screen.findByRole("heading", { name: /order #42/i })).toBeInTheDocument();
  });

  it("redirects anonymous visitors to sign in", async () => {
    mocks.authenticated = false;

    renderRoute("/cart");

    await waitFor(() =>
      expect(screen.getByTestId("location")).toHaveTextContent(
        /^\/login\?next=%2Fcart$/,
      ),
    );
    expect(screen.queryByRole("heading", { name: /^cart$/i })).not.toBeInTheDocument();
  });
});
