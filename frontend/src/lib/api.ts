import type {
  AuthTokenResponse,
  CartResponse,
  ConfirmationIssueResponse,
  ConfirmationStatusResponse,
  DietType,
  HealthPayload,
  OrderListResponse,
  OrderPreviewResponse,
  OrderResponse,
  ProfileResponse,
  RestaurantListResponse,
  RestaurantMenuResponse,
  RestaurantSummary,
} from "./types";

export const API_BASE_URL = (
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api/v1"
).replace(/\/+$/, "");

export class ApiError extends Error {
  status: number;
  code: string;

  constructor(message: string, status: number, code = "api_error") {
    super(message);
    this.status = status;
    this.code = code;
  }
}

async function request<T>(
  path: string,
  options: RequestInit & { token?: string | null } = {}
): Promise<T> {
  const { token, headers, ...rest } = options;
  const finalHeaders: Record<string, string> = {
    Accept: "application/json",
    ...(rest.body ? { "Content-Type": "application/json" } : {}),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(headers as Record<string, string> | undefined),
  };

  const res = await fetch(`${API_BASE_URL}${path}`, {
    ...rest,
    cache: "no-store",
    headers: finalHeaders,
  });

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    let code = `http_${res.status}`;
    try {
      const data = await res.json();
      if (data?.error?.message) message = data.error.message;
      if (data?.error?.code) code = data.error.code;
    } catch {
      // ignore non-JSON body
    }
    throw new ApiError(message, res.status, code);
  }
  return (await res.json()) as T;
}

export async function fetchBackendHealth(): Promise<HealthPayload> {
  return request<HealthPayload>("/health");
}

// Auth & Profile
export async function registerUser(payload: {
  email: string;
  display_name: string;
  password: string;
  diet: DietType;
  allergens: string[];
  city: string;
  default_address?: string;
  budget_inr?: number;
}): Promise<AuthTokenResponse> {
  return request<AuthTokenResponse>("/auth/register", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function loginUser(payload: {
  email: string;
  password: string;
}): Promise<AuthTokenResponse> {
  return request<AuthTokenResponse>("/auth/login", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function fetchProfile(token: string): Promise<ProfileResponse> {
  return request<ProfileResponse>("/profile", { token });
}

export async function updateProfile(
  token: string,
  payload: Partial<{
    display_name: string;
    diet: DietType;
    allergens: string[];
    city: string;
    default_address: string;
    budget_inr: number;
  }>
): Promise<ProfileResponse> {
  return request<ProfileResponse>("/profile", {
    method: "PATCH",
    token,
    body: JSON.stringify(payload),
  });
}

// Restaurants & Menus
export async function fetchRestaurants(params: {
  city?: string;
  cuisine?: string;
  diet?: string;
  min_rating?: number;
  max_price_band?: number;
  max_eta_minutes?: number;
  page?: number;
  page_size?: number;
}): Promise<RestaurantListResponse> {
  const sp = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== "") sp.set(k, String(v));
  });
  const q = sp.toString();
  return request<RestaurantListResponse>(`/restaurants${q ? `?${q}` : ""}`);
}

export async function fetchRestaurantDetail(
  id: string
): Promise<RestaurantSummary> {
  return request<RestaurantSummary>(`/restaurants/${encodeURIComponent(id)}`);
}

export async function fetchRestaurantMenu(
  id: string,
  params: {
    diet?: string;
    veg_type?: string;
    jain_only?: boolean;
    max_price?: number;
    exclude_allergens?: string;
  } = {}
): Promise<RestaurantMenuResponse> {
  const sp = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== "" && v !== false) sp.set(k, String(v));
  });
  const q = sp.toString();
  return request<RestaurantMenuResponse>(
    `/restaurants/${encodeURIComponent(id)}/menu${q ? `?${q}` : ""}`
  );
}

// Cart
export async function fetchCart(token: string): Promise<CartResponse> {
  return request<CartResponse>("/cart", { token });
}

export async function addCartItem(
  token: string,
  dish_id: string,
  quantity: number
): Promise<CartResponse> {
  return request<CartResponse>("/cart/items", {
    method: "POST",
    token,
    body: JSON.stringify({ dish_id, quantity }),
  });
}

export async function updateCartItemQty(
  token: string,
  dish_id: string,
  quantity: number
): Promise<CartResponse> {
  return request<CartResponse>(`/cart/items/${encodeURIComponent(dish_id)}`, {
    method: "PATCH",
    token,
    body: JSON.stringify({ quantity }),
  });
}

export async function removeCartItem(
  token: string,
  dish_id: string
): Promise<CartResponse> {
  return request<CartResponse>(`/cart/items/${encodeURIComponent(dish_id)}`, {
    method: "DELETE",
    token,
  });
}

// Order preview, confirmations & placement
export async function previewOrder(
  token: string,
  delivery_address?: string
): Promise<OrderPreviewResponse> {
  return request<OrderPreviewResponse>("/orders/preview", {
    method: "POST",
    token,
    body: JSON.stringify(delivery_address ? { delivery_address } : {}),
  });
}

export async function issueConfirmation(
  token: string,
  delivery_address: string
): Promise<ConfirmationIssueResponse> {
  return request<ConfirmationIssueResponse>("/confirmations", {
    method: "POST",
    token,
    body: JSON.stringify({ delivery_address }),
  });
}

export async function confirmOrderFirst(
  token: string,
  confirmationId: string,
  confirmation_secret: string
): Promise<ConfirmationStatusResponse> {
  return request<ConfirmationStatusResponse>(
    `/confirmations/${encodeURIComponent(confirmationId)}/confirm`,
    {
      method: "POST",
      token,
      body: JSON.stringify({ confirmation_secret }),
    }
  );
}

export async function confirmOrderSecond(
  token: string,
  confirmationId: string,
  confirmation_secret: string
): Promise<ConfirmationStatusResponse> {
  return request<ConfirmationStatusResponse>(
    `/confirmations/${encodeURIComponent(confirmationId)}/confirm-second`,
    {
      method: "POST",
      token,
      body: JSON.stringify({ confirmation_secret }),
    }
  );
}

export async function placeOrder(
  token: string,
  confirmation_id: string,
  confirmation_secret: string
): Promise<OrderResponse> {
  return request<OrderResponse>("/orders", {
    method: "POST",
    token,
    body: JSON.stringify({ confirmation_id, confirmation_secret }),
  });
}

export async function fetchOrders(token: string): Promise<OrderListResponse> {
  return request<OrderListResponse>("/orders", { token });
}

export async function fetchOrderDetail(
  token: string,
  orderId: string
): Promise<OrderResponse> {
  return request<OrderResponse>(`/orders/${encodeURIComponent(orderId)}`, {
    token,
  });
}

export async function cancelOrder(
  token: string,
  orderId: string,
  reason?: string
): Promise<OrderResponse> {
  return request<OrderResponse>(
    `/orders/${encodeURIComponent(orderId)}/cancel`,
    {
      method: "POST",
      token,
      body: JSON.stringify(reason ? { reason } : {}),
    }
  );
}
