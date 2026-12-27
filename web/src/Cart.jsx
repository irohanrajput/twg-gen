const WIDE_SCREEN = "(min-width: 800px)";

function CartDetails({ cart }) {
  if (cart.items.length === 0) {
    return <p>Your cart is empty. Dishes that Genie adds show up here.</p>;
  }
  return (
    <>
      <strong>{cart.restaurant_name}</strong>
      <ul>
        {cart.items.map((item) => (
          <li key={item.dish_id}>
            <span>{item.quantity} × {item.name}</span>
            <span>₹{item.price * item.quantity}</span>
          </li>
        ))}
      </ul>
      <p>Total ₹{cart.total}, about {cart.eta_minutes} min</p>
      {cart.over_budget && <p className="error">This is over your budget.</p>}
      {cart.problems.map((problem) => <p key={problem} className="error">{problem}</p>)}
    </>
  );
}

export default function Cart({ cart, error }) {
  return (
    <aside>
      <details open={matchMedia(WIDE_SCREEN).matches}>
        <summary>Cart {cart && `₹${cart.total}`}</summary>
        {error && <p className="error" role="alert">{error}</p>}
        {cart && <CartDetails cart={cart} />}
        {!cart && !error && <p>Loading your cart…</p>}
      </details>
    </aside>
  );
}
