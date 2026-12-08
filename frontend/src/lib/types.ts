export type Role = "customer" | "admin";

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: Role;
}

export interface Category {
  id: number;
  name: string;
  slug: string;
}

export interface ProductSummary {
  id: number;
  name: string;
  slug: string;
  price: string;
  image_url: string | null;
  category: Category;
}

export interface ProductDetail extends ProductSummary {
  description: string;
  stock: number;
  avg_rating: number;
  review_count: number;
}

export interface ProductListResponse {
  items: ProductSummary[];
  total: number;
  page: number;
  page_size: number;
}

export interface CartItem {
  id: number;
  product_id: number;
  name: string;
  unit_price: string;
  quantity: number;
  line_total: string;
  stock: number;
}

export interface Cart {
  id: number;
  items: CartItem[];
  subtotal: string;
}

export interface OrderItem {
  product_id: number;
  product_name: string;
  unit_price: string;
  quantity: number;
  line_total: string;
}

export interface Order {
  id: number;
  status: string;
  total: string;
  shipping_address: string;
  created_at: string;
  items: OrderItem[];
}

export interface Review {
  id: number;
  product_id: number;
  rating: number;
  title: string | null;
  body: string;
  created_at: string;
  reviewer: string;
}

export interface ReviewListResponse {
  items: Review[];
  total: number;
  page: number;
  page_size: number;
}

export interface DashboardStats {
  product_count: number;
  order_count: number;
  low_stock_count: number;
  revenue: string;
  orders_by_status: Record<string, number>;
}

export interface AdminOrder extends Order {
  customer_email: string;
}

export interface AdminOrderListResponse {
  items: AdminOrder[];
  total: number;
  page: number;
  page_size: number;
}

export interface AdminProduct {
  id: number;
  name: string;
  slug: string;
  category_id: number;
  description: string;
  price: string;
  image_url: string | null;
  stock: number;
}
