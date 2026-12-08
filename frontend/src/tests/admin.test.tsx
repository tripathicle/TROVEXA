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
  put: vi.fn(),
  delete: vi.fn(),
  setToken: vi.fn(),
  user: null as null | {
    id: number;
    email: string;
    full_name: string;
    role: "customer" | "admin";
  },
}));

vi.mock("../lib/api", () => ({
  api: {
    get: mocks.get,
    post: mocks.post,
    patch: mocks.patch,
    put: mocks.put,
    delete: mocks.delete,
  },
  tokenStore: { get: () => null, set: mocks.setToken },
  errorMessage: (error: unknown, fallback = "Something went wrong") =>
    (error as { response?: { data?: { detail?: string } } })?.response?.data?.detail ??
    fallback,
}));

const adminUser = {
  id: 1,
  email: "admin@trovexa.dev",
  full_name: "Avery Admin",
  role: "admin" as const,
};
const customerUser = {
  id: 2,
  email: "customer@trovexa.dev",
  full_name: "Casey Customer",
  role: "customer" as const,
};
const category = { id: 1, name: "Audio", slug: "audio" };
const product = {
  id: 7,
  name: "Aurora Wireless Headphones",
  slug: "aurora-wireless-headphones",
  price: "129.99",
  image_url: null,
  category,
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
  mocks.user = adminUser;
  mocks.get.mockReset();
  mocks.post.mockReset();
  mocks.patch.mockReset();
  mocks.put.mockReset();
  mocks.delete.mockReset();
  mocks.setToken.mockReset();

  mocks.get.mockImplementation((url: string) => {
    switch (url) {
      case "/auth/csrf":
        return Promise.resolve({ data: { csrf_token: "csrf-token" } });
      case "/auth/me":
        return mocks.user
          ? Promise.resolve({ data: mocks.user })
          : Promise.reject({ response: { status: 401 } });
      case "/admin/dashboard":
        return Promise.resolve({
          data: {
            product_count: 12,
            order_count: 3,
            low_stock_count: 1,
            revenue: "259.98",
            orders_by_status: {
              pending: 0,
              paid: 2,
              processing: 0,
              shipped: 1,
              delivered: 0,
              cancelled: 0,
            },
          },
        });
      case "/admin/orders":
        return Promise.resolve({
          data: {
            items: [
              {
                id: 42,
                status: "paid",
                total: "129.99",
                shipping_address: "1 Test St",
                created_at: "2026-12-04T12:00:00Z",
                customer_email: "customer@trovexa.dev",
                items: [],
              },
            ],
            total: 1,
            page: 1,
            page_size: 12,
          },
        });
      case "/categories":
        return Promise.resolve({ data: [category] });
      case "/products":
        return Promise.resolve({
          data: { items: [product], total: 1, page: 1, page_size: 12 },
        });
      default:
        return Promise.reject(new Error(`Unexpected GET ${url}`));
    }
  });

  mocks.post.mockImplementation((url: string) => {
    if (url === "/auth/refresh") {
      return mocks.user
        ? Promise.resolve({ data: { access_token: "access-token" } })
        : Promise.reject({ response: { status: 401 } });
    }
    if (url === "/products") {
      return Promise.resolve({
        data: {
          id: 99,
          name: "New Product",
          slug: "new-product",
          category_id: 1,
          description: "Desc",
          price: "10.00",
          image_url: null,
          stock: 5,
        },
      });
    }
    if (url === "/categories") {
      return Promise.resolve({ data: { id: 2, name: "Home", slug: "home" } });
    }
    return Promise.reject(new Error(`Unexpected POST ${url}`));
  });
  mocks.patch.mockResolvedValue({ data: { ...product, status: "processing" } });
  mocks.put.mockResolvedValue({ data: product });
  mocks.delete.mockResolvedValue({ data: null });
});

describe("admin", () => {
  it("redirects customers away from admin pages", async () => {
    mocks.user = customerUser;

    renderRoute("/admin");

    await waitFor(() =>
      expect(screen.getByTestId("location")).toHaveTextContent(/^\/$/),
    );
    expect(screen.queryByText(/live counts/i)).not.toBeInTheDocument();
  });

  it("shows live dashboard counts for admins", async () => {
    renderRoute("/admin");

    expect(await screen.findByTestId("stat-products")).toHaveTextContent("12");
    expect(screen.getByTestId("stat-orders")).toHaveTextContent("3");
    expect(screen.getByTestId("stat-low-stock")).toHaveTextContent("1");
    expect(screen.getByTestId("stat-revenue")).toHaveTextContent("$259.98");
  });

  it("creates a product from the admin form", async () => {
    renderRoute("/admin/products/new");

    fireEvent.change(await screen.findByLabelText(/^name$/i), {
      target: { value: "New Product" },
    });
    fireEvent.change(screen.getByLabelText(/^slug$/i), {
      target: { value: "new-product" },
    });
    await screen.findByRole("option", { name: "Audio" });
    fireEvent.change(screen.getByLabelText(/^category$/i), {
      target: { value: "1" },
    });
    fireEvent.change(screen.getByLabelText(/^price$/i), {
      target: { value: "10.00" },
    });
    fireEvent.change(screen.getByLabelText(/^stock$/i), {
      target: { value: "5" },
    });
    fireEvent.change(screen.getByLabelText(/^description$/i), {
      target: { value: "Desc" },
    });
    fireEvent.click(screen.getByRole("button", { name: /save product/i }));

    await waitFor(() =>
      expect(mocks.post).toHaveBeenCalledWith(
        "/products",
        expect.objectContaining({
          name: "New Product",
          slug: "new-product",
          category_id: 1,
          price: "10.00",
          stock: 5,
          description: "Desc",
        }),
      ),
    );
  });
});
