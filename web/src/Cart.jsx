import { ItemList } from "./Cards.jsx";

const WIDE_SCREEN = "(min-width: 800px)";

function CartDetails({ cart, onContinue, onClear, onQuantity }) {
  if (cart.items.length === 0) {
    return <p>Your cart is empty. Dishes you add show up here.</p>;
  }
  return (
    <>
      <ItemList items={cart.items} onQuantity={onQuantity} />
      <p>Total ₹{cart.total}, about {cart.eta_minutes} min</p>
      {cart.over_budget && <p className="error">This is over your budget.</p>}
      {cart.problems.map((problem) => <p key={problem} className="error">{problem}</p>)}
      {onContinue && <button onClick={onContinue}>Continue</button>}{" "}
      {onClear && <button className="quiet" onClick={onClear}>Clear cart</button>}
    </>
  );
}

export default function Cart({ cart, error, onContinue, onClear, onQuantity }) {
  return (
    <details open={matchMedia(WIDE_SCREEN).matches}>
      <summary>Cart {cart && `₹${cart.total}`}</summary>
      {error && <p className="error" role="alert">{error}</p>}
      {cart && (
        <CartDetails
          cart={cart}
          onContinue={onContinue}
          onClear={onClear}
          onQuantity={onQuantity}
        />
      )}
      {!cart && !error && <p>Loading your cart…</p>}
    </details>
  );
}
