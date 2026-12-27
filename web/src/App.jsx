import { useCallback, useEffect, useRef, useState } from "react";
import { getJson, logOut, UNAUTHORIZED } from "./api.js";
import Cart from "./Cart.jsx";
import Chat from "./Chat.jsx";
import City from "./City.jsx";
import Login from "./Login.jsx";
import Orders, { isActive } from "./Orders.jsx";
import Share from "./Share.jsx";
import useCart from "./useCart.js";

const TOKEN_KEY = "twiggy-token";
const ORDER_CHECK_MS = 3000;
const SESSION_ENDED = "Your session has ended. Please log in again.";

export default function App() {
  const [token, setToken] = useState(localStorage.getItem(TOKEN_KEY));
  const [notice, setNotice] = useState("");
  const [orders, setOrders] = useState([]);
  const [ordersError, setOrdersError] = useState("");
  const [chatNumber, setChatNumber] = useState(1);
  const chat = useRef(null);

  function enter(newToken) {
    localStorage.setItem(TOKEN_KEY, newToken);
    setToken(newToken);
  }

  const leave = useCallback((message) => {
    localStorage.removeItem(TOKEN_KEY);
    setToken(null);
    setOrders([]);
    setNotice(message);
  }, []);

  const endSession = useCallback(() => leave(SESSION_ENDED), [leave]);
  const { cart, error: cartError, showCart, loadCart, cartActions } = useCart(token, endSession);

  const loadOrders = useCallback(() => {
    getJson("/api/orders", { token })
      .then((newOrders) => {
        setOrders(newOrders);
        setOrdersError("");
      })
      .catch((error) => {
        if (error.status === UNAUTHORIZED) {
          endSession();
        } else {
          setOrdersError(error.message);
        }
      });
  }, [token, endSession]);

  useEffect(() => {
    if (token) {
      loadOrders();
    }
  }, [token, chatNumber, loadOrders]);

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
        <Cart
          cart={cart}
          error={cartError}
          onContinue={() => chat.current.continueOrder()}
          onClear={cartActions.clear}
          onQuantity={cartActions.changeQuantity}
        />
        <Share token={token} />
        <Orders orders={orders} error={ordersError} />
      </aside>
      <Chat
        key={chatNumber}
        ref={chat}
        token={token}
        cart={cart}
        orders={orders}
        onCart={showCart}
        cartActions={cartActions}
        onOrderChange={loadOrders}
        onSessionEnd={endSession}
      />
    </div>
  );
}
