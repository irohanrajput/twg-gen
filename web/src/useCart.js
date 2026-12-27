import { useCallback, useEffect, useRef, useState } from "react";
import { getJson, UNAUTHORIZED } from "./api.js";

const CART_CHECK_MS = 2000;

export default function useCart(token, onSessionEnd) {
  const [cart, setCart] = useState(null);
  const [saveError, setSaveError] = useState("");
  const [loadError, setLoadError] = useState("");
  const changeCount = useRef(0);

  const showCart = useCallback((newCart) => {
    changeCount.current += 1;
    setCart(newCart);
    setSaveError("");
    setLoadError("");
  }, []);

  const loadCart = useCallback(async () => {
    const countBefore = changeCount.current;
    try {
      const newCart = await getJson("/api/cart", { token });
      if (countBefore === changeCount.current) {
        setCart(newCart);
        setLoadError("");
      }
    } catch (error) {
      if (error.status === UNAUTHORIZED) {
        onSessionEnd();
      } else {
        setLoadError(error.message);
      }
    }
  }, [token, onSessionEnd]);

  useEffect(() => {
    if (!token) {
      setCart(null);
      return;
    }
    loadCart();
    const timer = setInterval(loadCart, CART_CHECK_MS);
    return () => clearInterval(timer);
  }, [token, loadCart]);

  async function save(path, options) {
    changeCount.current += 1;
    try {
      showCart(await getJson(path, { token, ...options }));
      return "";
    } catch (error) {
      setSaveError(error.message);
      return error.message;
    }
  }

  function add(dishId) {
    return save("/api/cart/items", { body: { dish_id: dishId } });
  }

  function changeQuantity(dishId, quantity) {
    return save(`/api/cart/items/${dishId}`, { body: { quantity }, method: "PATCH" });
  }

  function clear() {
    return save("/api/cart", { method: "DELETE" });
  }

  return {
    cart,
    error: saveError || loadError,
    showCart,
    loadCart,
    cartActions: { add, changeQuantity, clear },
  };
}
