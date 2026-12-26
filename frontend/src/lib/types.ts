export type DietType = "veg" | "jain" | "eggetarian" | "nonveg";

export type OrderStatus =
  | "placed"
  | "accepted"
  | "preparing"
  | "out_for_delivery"
  | "delivered"
  | "cancelled";

export type ConfirmationStatus =
  | "issued"
  | "first_confirmed"
  | "ready_to_place"
  | "consumed"
  | "expired"
  | "invalidated";

export interface HealthPayload {
  status: "ok" | "degraded";
  service: string;
  version: string;
  environment: string;
  timestamp: string;
  database: {
    status: "connected" | "unavailable";
    dialect: string;
  };
}

export interface AuthTokenResponse {
  access_token: string;
  token_type: "bearer";
  expires_at: string;
}

export interface ProfileResponse {
  user_id: string;
  email: string;
  display_name: string;
  role: string;
  diet: DietType;
  allergens: string[];
  city: string;
  default_address: string | null;
  budget_inr: number | null;
}

export interface RestaurantSummary {
  id: string;
  name: string;
  city: string;
  cuisine: string;
  description: string;
  lat: number;
  lng: number;
  rating: number;
  open_hours: string;
  is_open: boolean;
  price_band: number;
  estimated_eta_minutes: number;
  eta_is_estimated: boolean;
}

export interface RestaurantListResponse {
  items: RestaurantSummary[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface DishItem {
  id: string;
  restaurant_id: string;
  name: string;
  veg_type: "veg" | "egg" | "nonveg";
  jain_friendly: boolean;
  spice_level: number;
  allergens: string[];
  price: number;
  prep_minutes: number;
  rating: number;
}

export interface RestaurantMenuResponse {
  restaurant: RestaurantSummary;
  dishes: DishItem[];
  total_dishes: number;
  safety_note: string;
}

export interface CartItemDetail {
  dish_id: string;
  name: string;
  quantity: number;
  unit_price_inr: number;
  line_total_inr: number;
  veg_type: string;
  jain_friendly: boolean;
  spice_level: number;
  allergens: string[];
  prep_minutes: number;
}

export interface CartResponse {
  cart_id: string | null;
  restaurant_id: string | null;
  restaurant_name: string | null;
  restaurant_is_open: boolean | null;
  version: number;
  items: CartItemDetail[];
  item_count: number;
  subtotal_inr: number;
}

export interface EtaResponse {
  prep_minutes: number;
  travel_minutes: number;
  buffer_minutes: number;
  total_eta_minutes: number;
  distance_km: number | null;
  eta_is_estimated: boolean;
  coordinate_source: string;
}

export interface OrderPreviewResponse {
  cart_id: string | null;
  restaurant: RestaurantSummary | null;
  items: CartItemDetail[];
  subtotal_inr: number;
  total_inr: number;
  eta: EtaResponse | null;
  is_orderable: boolean;
  warnings: string[];
  rejection_reasons: string[];
}

export interface ConfirmationIssueResponse {
  confirmation_id: string;
  confirmation_secret: string;
  status: ConfirmationStatus;
  currency: "INR";
  subtotal_inr: number;
  total_inr: number;
  requires_double_confirm: boolean;
  required_confirmations: number;
  confirmation_count: number;
  expires_at: string;
  message: string;
}

export interface ConfirmationStatusResponse {
  confirmation_id: string;
  cart_id: string;
  status: ConfirmationStatus;
  currency: "INR";
  subtotal_inr: number;
  total_inr: number;
  requires_double_confirm: boolean;
  required_confirmations: number;
  confirmation_count: number;
  first_confirmed_at: string | null;
  second_confirmed_at: string | null;
  expires_at: string;
  consumed_at: string | null;
  invalidated_at: string | null;
  order_id: string | null;
}

export interface OrderItemSnapshot {
  dish_id: string;
  dish_name_snapshot: string;
  quantity: number;
  unit_price_inr: number;
  line_total_inr: number;
}

export interface OrderEventRecord {
  event_type: string;
  payload: Record<string, unknown>;
  created_at: string;
}

export interface OrderResponse {
  id: string;
  restaurant_id: string;
  status: OrderStatus;
  subtotal_inr: number;
  total_inr: number;
  delivery_address: string;
  estimated_eta_minutes: number | null;
  eta_is_estimated: boolean;
  placed_at: string;
  updated_at: string;
  items: OrderItemSnapshot[];
  events: OrderEventRecord[];
}

export interface OrderListResponse {
  items: OrderResponse[];
  total: number;
}

export interface ToolTraceItem {
  order: number;
  tool_name: string;
  status: "completed" | "failed";
  summary: string;
  error_code: string | null;
}

export interface AgentChatResponse {
  conversation_id: string;
  response: string;
  provider_used: string;
  fallback_triggered: boolean;
  tool_traces: ToolTraceItem[];
}
