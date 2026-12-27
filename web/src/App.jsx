import { useCallback, useEffect, useState } from "react";
import { getJson, logOut, UNAUTHORIZED } from "./api.js";
import Cart from "./Cart.jsx";
import Chat from "./Chat.jsx";
import City from "./City.jsx";
import Login from "./Login.jsx";
import Orders, { isActive } from "./Orders.jsx";

const TOKEN_KEY = "twiggy-token";
const ORDER_CHECK_MS = 3000;
const SESSION_ENDED = "Your session has ended. Please log in again.";

export default function App() {
  const [token, setToken] = useState(localStorage.getItem(TOKEN_KEY));
  const [notice, setNotice] = useState("");
  const [cart, setCart] = useState(null);
  const [cartError, setCartError] = useState("");
  const [orders, setOrders] = useState([]);
  const [ordersError, setOrdersError] = useState("");
  const [chatNumber, setChatNumber] = useState(1);

  function enter(newToken) {
    localStorage.setItem(TOKEN_KEY, newToken);
    setToken(newToken);
  }

  const leave = useCallback((message) => {
    localStorage.removeItem(TOKEN_KEY);
    setToken(null);
    setCart(null);
    setOrders([]);
    setNotice(message);
  }, []);

  const showCart = useCallback((newCart) => {
    setCart(newCart);
    setCartError("");
  }, []);

  const loadCart = useCallback(() => {
    getJson("/api/cart", { token })
      .then(showCart)
      .catch((error) => {
        if (error.status === UNAUTHORIZED) {
          leave(SESSION_ENDED);
        } else {
          setCartError(error.message);
        }
      });
  }, [token, leave, showCart]);

  async function saveCart(path, options) {
    try {
      showCart(await getJson(path, { token, ...options }));
      return "";
    } catch (error) {
      setCartError(error.message);
      return error.message;
    }
  }

  function addDish(dishId) {
    return saveCart("/api/cart/items", { body: { dish_id: dishId } });
  }

  function changeQuantity(dishId, quantity) {
    return saveCart(`/api/cart/items/${dishId}`, { body: { quantity }, method: "PATCH" });
  }

  function clearCart() {
    return saveCart("/api/cart", { method: "DELETE" });
  }

  async function replaceCart(dishId) {
    return (await clearCart()) || addDish(dishId);
  }

  const loadOrders = useCallback(() => {
    getJson("/api/orders", { token })
      .then((newOrders) => {
        setOrders(newOrders);
        setOrdersError("");
      })
      .catch((error) => {
        if (error.status === UNAUTHORIZED) {
          leave(SESSION_ENDED);
        } else {
          setOrdersError(error.message);
        }
      });
  }, [token, leave]);

  useEffect(() => {
    if (token) {
      loadCart();
      loadOrders();
    }
  }, [token, chatNumber, loadCart, loadOrders]);

  const hasActiveOrder = orders.some(isActive);
  useEffect(() => {
    if (!hasActiveOrder) {
      return;
    }
    const timer = setInterval(loadOrders, ORDER_CHECK_MS);
    return () => clearInterval(timer);
  }, [hasActiveOrder, loadOrders]);

  function handleLogOut() {
    logOut(token).catch(() => {});
    leave("");
  }

  if (!token) {
    return <Login notice={notice} onLogin={enter} />;
  }
  return (
    <div className="app">
      <header>
        <h1>Twiggy Genie</h1>
        <City token={token} onChange={loadCart} />
        <button className="quiet" onClick={() => setChatNumber(chatNumber + 1)}>New chat</button>
        <button className="quiet" onClick={handleLogOut}>Log out</button>
      </header>
      <aside>
        <Cart cart={cart} error={cartError} onClear={clearCart} onQuantity={changeQuantity} />
        <Orders orders={orders} error={ordersError} />
      </aside>
      <Chat
        key={chatNumber}
        token={token}
        cart={cart}
        orders={orders}
        onCart={showCart}
        cartActions={{ add: addDish, changeQuantity, replace: replaceCart }}
        onOrderChange={loadOrders}
        onSessionEnd={() => leave(SESSION_ENDED)}
      />
    </div>
  );
}
