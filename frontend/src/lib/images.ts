/**
 * Deterministic visual asset helpers mapping real cuisines to generated local imagery.
 */
export function getCuisineImage(cuisine?: string | null): string {
  const key = (cuisine ?? "").toLowerCase();
  if (key.includes("south")) return "/images/south-indian.png";
  if (key.includes("biryani") || key.includes("north") || key.includes("street")) {
    return "/images/restaurant-hero.png";
  }
  return "/images/south-indian.png";
}

export function getDishImage(name?: string | null): string {
  const key = (name ?? "").toLowerCase();
  if (
    key.includes("dosa") ||
    key.includes("idli") ||
    key.includes("vada") ||
    key.includes("upma")
  ) {
    return "/images/south-indian.png";
  }
  return "/images/restaurant-hero.png";
}

export const FRIENDLY_TOOL_LABELS: Record<string, string> = {
  search_restaurants: "Searching open restaurants…",
  get_menu: "Checking menu & allergens…",
  add_to_cart: "Updating your cart…",
  view_cart: "Reviewing your cart…",
  preview_order: "Calculating order total & ETA…",
  place_order: "Verifying confirmation & placing order…",
  track_order: "Checking live order status…",
  cancel_order: "Updating order cancellation…",
};
