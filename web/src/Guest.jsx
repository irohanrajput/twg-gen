import { useCallback, useState } from "react";
import Cart from "./Cart.jsx";
import Chat from "./Chat.jsx";
import useCart from "./useCart.js";

export default function Guest({ token }) {
  const [hasEnded, setHasEnded] = useState(false);
  const endSession = useCallback(() => setHasEnded(true), []);
  const { cart, error, showCart, cartActions } = useCart(hasEnded ? null : token, endSession);

  if (hasEnded) {
    return (
      <main className="login">
        <h1>Twiggy Genie</h1>
        <p className="error" role="alert">
          This link has expired or is not complete. Ask your friend for a new one.
        </p>
      </main>
    );
  }
  return (
    <div className="app">
      <header>
        <h1>Twiggy Genie</h1>
        <span>Your friend's cart</span>
      </header>
      <aside>
        <Cart cart={cart} error={error} onQuantity={cartActions.changeQuantity} />
        <p className="muted">Ask Genie for food and add what you want. Your friend places the order.</p>
      </aside>
      <Chat
        token={token}
        cart={cart}
        orders={[]}
        isGuest
        onCart={showCart}
        cartActions={cartActions}
        onSessionEnd={endSession}
      />
    </div>
  );
}
