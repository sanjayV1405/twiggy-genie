/**
 * Deterministic real food photography mapping backed by locally stored
 * high-resolution assets in `frontend/public/images/`.
 */

const CUISINE_POOLS: Record<string, string[]> = {
  "south indian": ["/images/south-indian.jpg", "/images/south-indian-2.jpg"],
  "north indian": ["/images/north-indian.jpg", "/images/north-indian-2.jpg", "/images/hero-feast-2.jpg"],
  biryani: ["/images/hero-feast.jpg", "/images/biryani-2.jpg", "/images/biryani.jpg"],
  chinese: ["/images/chinese.jpg", "/images/chinese-2.jpg"],
  healthy: ["/images/healthy.jpg", "/images/healthy-2.jpg"],
  seafood: ["/images/seafood.jpg", "/images/seafood-2.jpg"],
  "street food": ["/images/street-food.jpg", "/images/street-food-2.jpg", "/images/burger.jpg"],
  desserts: ["/images/desserts.jpg", "/images/desserts-2.jpg"],
};

const ALL_FALLBACKS = [
  "/images/hero-feast.jpg",
  "/images/north-indian.jpg",
  "/images/biryani-2.jpg",
  "/images/chinese.jpg",
];

function hashIndex(seed: string, mod: number): number {
  let h = 0;
  for (let i = 0; i < seed.length; i++) {
    h = (h * 31 + seed.charCodeAt(i)) >>> 0;
  }
  return mod > 0 ? h % mod : 0;
}

export function getCuisineImage(cuisine?: string | null, seed = ""): string {
  const key = (cuisine ?? "").trim().toLowerCase();
  const pool = CUISINE_POOLS[key] ?? ALL_FALLBACKS;
  return pool[hashIndex(seed || key, pool.length)];
}

export function getDishImage(name?: string | null, cuisine?: string | null, seed = ""): string {
  const n = (name ?? "").toLowerCase();
  if (n.includes("biryani") || n.includes("pulao") || n.includes("rice")) {
    return hashIndex(seed || n, 2) === 0 ? "/images/hero-feast.jpg" : "/images/biryani-2.jpg";
  }
  if (n.includes("paneer")) return "/images/north-indian-2.jpg";
  if (n.includes("dal") || n.includes("sambar") || n.includes("dosa") || n.includes("idli") || n.includes("upma")) {
    return "/images/south-indian.jpg";
  }
  if (n.includes("noodle") || n.includes("fried") || n.includes("manchurian") || n.includes("hakka")) {
    return "/images/chinese.jpg";
  }
  if (n.includes("momo") || n.includes("dumpling") || n.includes("dim sum")) {
    return "/images/chinese-2.jpg";
  }
  if (n.includes("salad") || n.includes("bowl") || n.includes("quinoa") || n.includes("sprout")) {
    return hashIndex(seed || n, 2) === 0 ? "/images/healthy.jpg" : "/images/healthy-2.jpg";
  }
  if (n.includes("prawn") || n.includes("shrimp")) return "/images/seafood-2.jpg";
  if (n.includes("fish") || n.includes("salmon") || n.includes("seafood") || n.includes("crab")) {
    return "/images/seafood.jpg";
  }
  if (n.includes("pizza")) return "/images/pizza.jpg";
  if (n.includes("burger")) return "/images/burger.jpg";
  if (n.includes("kebab") || n.includes("tikka") || n.includes("tandoori")) return "/images/biryani.jpg";
  if (n.includes("chaat") || n.includes("samosa") || n.includes("puri") || n.includes("roll") || n.includes("wrap")) {
    return hashIndex(seed || n, 2) === 0 ? "/images/street-food.jpg" : "/images/street-food-2.jpg";
  }
  if (n.includes("cake") || n.includes("brownie") || n.includes("chocolate") || n.includes("mousse")) {
    return "/images/desserts-2.jpg";
  }
  if (n.includes("sweet") || n.includes("dessert") || n.includes("halwa") || n.includes("jamun") || n.includes("pancake") || n.includes("ice cream")) {
    return "/images/desserts.jpg";
  }
  if (n.includes("chicken") || n.includes("curry") || n.includes("masala") || n.includes("butter")) {
    return hashIndex(seed || n, 2) === 0 ? "/images/north-indian.jpg" : "/images/hero-feast-2.jpg";
  }
  return getCuisineImage(cuisine, seed || n);
}

export const FRIENDLY_TOOL_LABELS: Record<string, string> = {
  search_restaurants: "Searching open restaurants…",
  get_menu: "Loading restaurant menu & allergens…",
  add_to_cart: "Updating your cart…",
  view_cart: "Checking your cart…",
  preview_order: "Calculating order preview & ETA…",
  place_order: "Verifying confirmation & placing order…",
  track_order: "Checking order status…",
  cancel_order: "Processing cancellation…",
};
