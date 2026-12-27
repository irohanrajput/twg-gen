import { useCallback, useEffect, useState } from "react";
import { getJson, logOut, UNAUTHORIZED } from "./api.js";
import Cart from "./Cart.jsx";
import Chat from "./Chat.jsx";
import Login from "./Login.jsx";

const TOKEN_KEY = "twiggy-token";
const SESSION_ENDED = "Your session has ended. Please log in again.";

export default function App() {
  const [token, setToken] = useState(localStorage.getItem(TOKEN_KEY));
  const [notice, setNotice] = useState("");
  const [cart, setCart] = useState(null);
  const [cartError, setCartError] = useState("");
  const [chatNumber, setChatNumber] = useState(1);

  function enter(newToken) {
    localStorage.setItem(TOKEN_KEY, newToken);
    setToken(newToken);
  }

  const leave = useCallback((message) => {
    localStorage.removeItem(TOKEN_KEY);
    setToken(null);
    setCart(null);
    setNotice(message);
  }, []);

  const showCart = useCallback((newCart) => {
    setCart(newCart);
    setCartError("");
  }, []);

  useEffect(() => {
    if (!token) {
      return;
    }
    getJson("/api/cart", { token })
      .then(showCart)
      .catch((error) => {
        if (error.status === UNAUTHORIZED) {
          leave(SESSION_ENDED);
        } else {
          setCartError(error.message);
        }
      });
  }, [token, chatNumber, leave, showCart]);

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
        <button className="quiet" onClick={() => setChatNumber(chatNumber + 1)}>New chat</button>
        <button className="quiet" onClick={handleLogOut}>Log out</button>
      </header>
      <Cart cart={cart} error={cartError} />
      <Chat
        key={chatNumber}
        token={token}
        onCart={showCart}
        onSessionEnd={() => leave(SESSION_ENDED)}
      />
    </div>
  );
}
