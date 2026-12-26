"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import {
  addCartItem,
  fetchCart,
  removeCartItem,
  updateCartItemQty,
} from "@/lib/api";
import type { CartResponse } from "@/lib/types";
import { useAuth } from "./AuthContext";

const EMPTY_CART: CartResponse = {
  cart_id: null,
  restaurant_id: null,
  restaurant_name: null,
  restaurant_is_open: null,
  version: 0,
  items: [],
  item_count: 0,
  subtotal_inr: 0,
};

interface CartContextValue {
  cart: CartResponse;
  busy: boolean;
  refreshCart: () => Promise<void>;
  addItem: (dishId: string, quantity?: number) => Promise<CartResponse>;
  updateQty: (dishId: string, quantity: number) => Promise<CartResponse>;
  removeItem: (dishId: string) => Promise<CartResponse>;
}

const CartContext = createContext<CartContextValue | null>(null);

export function CartProvider({ children }: { children: ReactNode }) {
  const { token } = useAuth();
  const [cart, setCart] = useState<CartResponse>(EMPTY_CART);
  const [busy, setBusy] = useState(false);

  const refreshCart = useCallback(async () => {
    if (!token) {
      setCart(EMPTY_CART);
      return;
    }
    try {
      const data = await fetchCart(token);
      setCart(data);
    } catch {
      setCart(EMPTY_CART);
    }
  }, [token]);

  useEffect(() => {
    void refreshCart();
  }, [refreshCart]);

  const addItem = useCallback(
    async (dishId: string, quantity = 1) => {
      if (!token) throw new Error("Please sign in first to add items to your cart.");
      setBusy(true);
      try {
        const updated = await addCartItem(token, dishId, quantity);
        setCart(updated);
        return updated;
      } finally {
        setBusy(false);
      }
    },
    [token]
  );

  const updateQty = useCallback(
    async (dishId: string, quantity: number) => {
      if (!token) throw new Error("Please sign in first.");
      setBusy(true);
      try {
        const updated = await updateCartItemQty(token, dishId, quantity);
        setCart(updated);
        return updated;
      } finally {
        setBusy(false);
      }
    },
    [token]
  );

  const removeItem = useCallback(
    async (dishId: string) => {
      if (!token) throw new Error("Please sign in first.");
      setBusy(true);
      try {
        const updated = await removeCartItem(token, dishId);
        setCart(updated);
        return updated;
      } finally {
        setBusy(false);
      }
    },
    [token]
  );

  return (
    <CartContext.Provider
      value={{ cart, busy, refreshCart, addItem, updateQty, removeItem }}
    >
      {children}
    </CartContext.Provider>
  );
}

export function useCart(): CartContextValue {
  const ctx = useContext(CartContext);
  if (!ctx) throw new Error("useCart must be used inside CartProvider");
  return ctx;
}
