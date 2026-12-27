import { useState } from "react";
import { getJson } from "./api.js";
import { ItemList } from "./Cards.jsx";

const WIDE_SCREEN = "(min-width: 800px)";

function CartDetails({ cart, onClear }) {
  if (cart.items.length === 0) {
    return <p>Your cart is empty. Dishes that Genie adds show up here.</p>;
  }
  return (
    <>
      <strong>{cart.restaurant_name}</strong>
      <ItemList items={cart.items} />
      <p>Total ₹{cart.total}, about {cart.eta_minutes} min</p>
      {cart.over_budget && <p className="error">This is over your budget.</p>}
      {cart.problems.map((problem) => <p key={problem} className="error">{problem}</p>)}
      <button className="quiet" onClick={onClear}>Clear cart</button>
    </>
  );
}

export default function Cart({ token, cart, error, onCart }) {
  const [clearError, setClearError] = useState("");

  async function clearCart() {
    setClearError("");
    try {
      onCart(await getJson("/api/cart", { token, method: "DELETE" }));
    } catch (problem) {
      setClearError(problem.message);
    }
  }

  const message = error || clearError;
  return (
    <details open={matchMedia(WIDE_SCREEN).matches}>
      <summary>Cart {cart && `₹${cart.total}`}</summary>
      {message && <p className="error" role="alert">{message}</p>}
      {cart && <CartDetails cart={cart} onClear={clearCart} />}
      {!cart && !error && <p>Loading your cart…</p>}
    </details>
  );
}
