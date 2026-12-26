# Phase 10 Frontend Plan — Twiggy Genie (Liquid Glass UI)

**Status:** Plan ready for review & approval. **Zero large-scale UI code implemented yet.**  
**Stack:** Existing Next.js 15 App Router, TypeScript (`strict: true`), Tailwind CSS 3.4, native `fetch` + SSE (`ReadableStream`). Zero extra heavy UI libraries.

---

## 1. Frontend Architecture Plan

```text
frontend/
├── public/
│   └── images/                # Generated 3D Genie chef mascot & food photography assets
├── src/
│   ├── app/
│   │   ├── globals.css        # Design tokens, liquid-glass utility classes, reduced-motion rules
│   │   ├── layout.tsx         # Root layout, Inter/Plus Jakarta Sans fonts, AppProviders, responsive NavShell
│   │   ├── page.tsx           # 1. Landing / Home (Splash hero + quick prompts + Discover/Start Ordering)
│   │   ├── chat/page.tsx      # 2. AI Genie Chat (SSE streaming + visible tool status pills + cards)
│   │   ├── restaurants/
│   │   │   ├── page.tsx       # 3. Restaurant Discovery (search, cuisine/diet/rating/ETA/price filters)
│   │   │   └── [id]/page.tsx  # 4. Restaurant Details & Menu (hero photo, filters, add-to-cart)
│   │   ├── cart/page.tsx      # 5. Cart (thumbnails, qty controls, remove, allergen/diet notice, Preview CTA)
│   │   ├── checkout/page.tsx  # 6. Order Preview & Secure Confirmation (1-step ≤ ₹2,000, 2-step > ₹2,000)
│   │   ├── orders/
│   │   │   └── [id]/page.tsx  # 7. Live Order Tracking (real backend status polling + route map card)
│   │   └── profile/page.tsx   # 8. User Profile & Preferences (auth login/register + diet/allergens/budget)
│   ├── components/
│   │   ├── layout/            # FloatingTopNav (desktop), BottomTabBar (mobile), GlassBackground
│   │   ├── ui/                # GlassCard, GradientButton, DietBadge, AllergenChip, Skeleton, ErrorBanner
│   │   ├── chat/              # GenieAvatar, MessageBubble, ToolStatusPill, ChatInput, SuggestedPrompts
│   │   ├── catalog/           # RestaurantCard, DishCard, MenuFilterBar
│   │   ├── cart/              # CartItemRow, BillSummary, SafetyNotice
│   │   ├── checkout/          # ConfirmationStepper (handles exact 1-step & 2-step > ₹2,000 flow)
│   │   ├── tracking/          # OrderTimeline, RouteMapPanel (real coords from backend only)
│   │   └── BackendHealthCard.tsx  # (existing — preserved)
│   ├── context/
│   │   ├── AuthContext.tsx    # Stores ONLY user bearer token in memory/sessionStorage; resolves /profile
│   │   └── CartContext.tsx    # Live cart synced strictly with GET/POST/PATCH/DELETE /api/v1/cart
│   └── lib/
│       ├── api.ts             # Typed REST client bound to NEXT_PUBLIC_API_BASE_URL (zero secrets)
│       ├── sse.ts             # Real SSE parser for POST /api/v1/agent/chat (stream=true)
│       ├── types.ts           # Exact TypeScript mirrors of backend Pydantic schemas
│       └── images.ts          # Deterministic cuisine/dish → local food photography mapper
```

### Key Architectural Rules
- **Zero backend secrets in frontend:** Only `NEXT_PUBLIC_API_BASE_URL` is used client-side. No Gemini, DeepSeek, or Supabase service-role keys anywhere in `frontend/`.
- **Zero fabricated data:**
  - Delivery fees are **not** invented — backend returns `subtotal_inr` and `total_inr` equal to subtotal (`₹0` extra charge unless backend adds one).
  - Order tracking renders **actual backend `status`**, `events`, and `estimated_eta_minutes` (`eta_is_estimated` labeled honestly). Never fabricates fake live GPS movement or fake order success.
  - Confirmation secrets live strictly in React component state during checkout and are **never** logged to `console` or `localStorage`.
- **Accessibility & Motion:** High-contrast slate text (`#0F172A` / `#334155`) over pearl-white frosted panels, full keyboard focus rings, ARIA labels on icon buttons, and `@media (prefers-reduced-motion: reduce)` disabling floating/spring animations.

---

## 2. Screen & Component Breakdown (All 8 Required Screens)

1. **Landing / Home (`/`):** Pearl-mist-lavender canvas with subtle drifting ambient orbs, bespoke 3D Genie Chef mascot, Twiggy Genie logo + *"Your AI Food Companion"* tagline, **Discover Restaurants** & **Start Ordering →** CTAs, floating quick-prompt chips, and compact live backend health pill.
2. **AI Genie Chat (`/chat`):** Floating translucent header with animated Genie avatar + online status, floating glass bubbles, **real SSE streaming** (`chunk` events), **live friendly MCP tool status pills** (`tool_started` / `tool_completed` / `tool_failed` — e.g., *"Searching open restaurants…"*, *"Checking menu & allergens…"*, without dumping raw JSON/internal stack traces), inline restaurant/dish cards, suggested prompt chips, and glass input bar with mic UI placeholder + send button.
3. **Restaurant Discovery (`/restaurants`):** Search bar, horizontal pill filters (City, Cuisine, Diet: `veg`/`jain`/`eggetarian`/`nonveg`, Min Rating, Max Price Band, Max ETA), generous food-photography glass cards with rating, cuisine, open badge, and estimated ETA.
4. **Restaurant Details & Menu (`/restaurants/[id]`):** Hero food banner, floating glass restaurant summary (preserving original `description` strictly as plain text — XSS-safe!), menu filter chips (diet, spice, max price, allergen exclusion), dish cards with exact DB `id`-keyed add-to-cart buttons (`+` animated spring feedback), allergen/Jain/veg badges, honest catalog allergen disclaimer banner, and sticky floating View Cart pill.
5. **Cart (`/cart`):** Translucent item rows with thumbnails, server-synced `+`/`−` quantity controls (`1..50`), remove action, server-computed `subtotal_inr`, dietary/allergen safety notice, and **Preview Order →** button (never places an order!).
6. **Order Preview & Secure Confirmation (`/checkout`):** Deterministic preview panel (`POST /api/v1/orders/preview`) showing warnings, rejection reasons, ETA (`eta_is_estimated` badge), delivery address input, **Issue Confirmation** step, explicit **Confirm Order** button (1 step for `≤ ₹2,000` including exactly `₹2,000`; **2 distinct explicit confirmation steps** for `> ₹2,000`), and final **Place Order** action (`POST /api/v1/orders`).
7. **Live Order Tracking (`/orders/[id]`):** Frosted glass order card over clean styled map backdrop showing restaurant `lat`/`lng` marker & destination indicator, real **5-state timeline** (`placed` → `accepted` → `preparing` → `out_for_delivery` → `delivered`, plus `cancelled` branch), real `events` timestamps, `estimated_eta_minutes`, order ID, eligible **Cancel Order** button (`placed`/`accepted` only), and Support button. Polls `GET /api/v1/orders/{id}`.
8. **User Profile & Preferences (`/profile`):** Sign in / Register / Quick Eval-Profile setup forms, plus editable `display_name`, `diet` (`veg`/`jain`/`eggetarian`/`nonveg`), `allergens` tag chips, `city`, `default_address`, and `budget_inr`.

---

## 3. Design Token System (`globals.css` & `tailwind.config.ts`)

| Token | Value | Usage |
| --- | --- | --- |
| `--bg-canvas` | `linear-gradient(135deg, #F8FAFC 0%, #EEF2FF 48%, #F3E8FF 100%)` | Pearl white → mist blue → soft lavender |
| `--glass-bg` | `rgba(255, 255, 255, 0.72)` | Translucent frosted panel fill |
| `--glass-bg-strong` | `rgba(255, 255, 255, 0.86)` | Modals, sticky bars, inputs |
| `--glass-border` | `rgba(255, 255, 255, 0.65)` | Crisp subtle white specular border |
| `--glass-blur` | `blur(20px) saturate(180%)` | Apple-style liquid glass backdrop filter |
| `--accent-gradient` | `linear-gradient(135deg, #6366F1 0%, #7C3AED 100%)` | Primary buttons, active pills, Genie bubbles |
| `--text-primary` | `#0F172A` | Headings, prices, key labels (WCAG AAA) |
| `--text-secondary` | `#475569` | Descriptions, metadata (WCAG AA+) |
| `--radius-card` | `24px` (`rounded-3xl`) | Generous Apple-inspired rounding |
| `--radius-pill` | `9999px` (`rounded-full`) | Buttons, filters, floating nav, avatars |
| `--shadow-glass` | `0 12px 36px rgba(99, 102, 241, 0.10), 0 2px 8px rgba(15, 23, 42, 0.04)` | Soft ambient floating elevation |

---

## 4. Exact Backend API Integration Mapping (Zero Invented Endpoints)

| Screen | Action | Real Backend Endpoint | Exact Fields / Enums Used |
| --- | --- | --- | --- |
| Global | Health pill | `GET /api/v1/health` | `status`, `database.status`, `version` |
| Profile / Auth | Register | `POST /api/v1/auth/register` | `email`, `display_name`, `password`, `diet`, `allergens`, `city`, `default_address`, `budget_inr` → `access_token` |
| Profile / Auth | Login | `POST /api/v1/auth/login` | `email`, `password` → `access_token` |
| Profile / Auth | Load / Edit profile | `GET/PATCH /api/v1/profile` | `user_id`, `email`, `display_name`, `diet` (`veg`/`jain`/`eggetarian`/`nonveg`), `allergens`, `city`, `default_address`, `budget_inr` |
| Chat | Send message (SSE) | `POST /api/v1/agent/chat` | `{message, conversation_id?, stream: true}` → SSE events `tool_started`, `tool_completed`, `tool_failed`, `chunk`, `final` |
| Chat | List / load threads | `GET /api/v1/agent/conversations[/{id}]` | `conversation_id`, `title`, `model_used`, `messages`, `tool_traces` |
| Discovery | Search restaurants | `GET /api/v1/restaurants` | `city`, `cuisine`, `diet`, `min_price_band`, `max_price_band`, `min_rating`, `max_eta_minutes`, `page`, `page_size` → `items`, `total`, `total_pages` |
| Menu | Restaurant + dishes | `GET /api/v1/restaurants/{id}/menu` | `restaurant`, `dishes` (`id`, `name`, `veg_type`, `jain_friendly`, `spice_level`, `allergens`, `price`, `prep_minutes`, `rating`), `safety_note` |
| Cart | View / Add / Qty / Del | `GET /api/v1/cart`, `POST /api/v1/cart/items`, `PATCH/DELETE /api/v1/cart/items/{dish_id}` | `cart_id`, `restaurant_id`, `restaurant_name`, `items`, `item_count`, `subtotal_inr`, `version` |
| Checkout | Deterministic preview | `POST /api/v1/orders/preview` | `is_orderable`, `subtotal_inr`, `total_inr`, `eta`, `warnings`, `rejection_reasons` |
| Checkout | Issue / Confirm / Confirm 2 | `POST /api/v1/confirmations`, `/{id}/confirm`, `/{id}/confirm-second`, `GET /{id}` | `confirmation_id`, `confirmation_secret` (memory only), `status`, `requires_double_confirm`, `required_confirmations`, `confirmation_count`, `expires_at` |
| Checkout | Place order | `POST /api/v1/orders` | `{confirmation_id, confirmation_secret, idempotency_key?}` → `OrderResponse` (`status: 'placed'`) |
| Tracking | List / Track / Cancel | `GET /api/v1/orders`, `GET /api/v1/orders/{id}`, `POST /api/v1/orders/{id}/cancel` | `placed`, `accepted`, `preparing`, `out_for_delivery`, `delivered`, `cancelled`, `events`, `estimated_eta_minutes`, `eta_is_estimated` |

---

## 5. Open Approval Note

- Generated visual assets (3D Genie Chef mascot + curated food/restaurant photos) will be saved to `frontend/public/images/` using the built-in image generator once you approve this plan.
- Once approved, I will build all 8 screens cleanly, verify `npm install && npm run typecheck && npm run build` (where network permits), and run the full backend regression suite.
