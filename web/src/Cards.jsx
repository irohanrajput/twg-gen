export function DishCard({ dish, disabled, onSend }) {
  return (
    <button
      className="card dish"
      disabled={disabled}
      onClick={() => onSend(`Add ${dish.name} from ${dish.restaurant}`)}
    >
      <span>
        <strong>{dish.name}</strong>
        <small>{dish.restaurant} · {dish.eta_minutes} min</small>
      </span>
      <span className="price">
        <strong>₹{dish.price}</strong>
        <small>Add</small>
      </span>
    </button>
  );
}

export function PreviewCard({ preview, disabled, onSend }) {
  const { cart, address } = preview;
  return (
    <section className="card">
      <strong>{cart.restaurant_name}</strong>
      <ItemList items={cart.items} />
      <p>Total <strong>₹{cart.total}</strong>, about {cart.eta_minutes} min</p>
      <p className="muted">Deliver to {address}</p>
      {cart.over_budget && <p className="error">This is over your budget.</p>}
      <button disabled={disabled} onClick={() => onSend("yes")}>Yes, place order</button>
    </section>
  );
}

export function ItemList({ items }) {
  return (
    <ul>
      {items.map((item) => (
        <li key={item.dish_id}>
          <span>{item.quantity} × {item.name}</span>
          <span>₹{item.price * item.quantity}</span>
        </li>
      ))}
    </ul>
  );
}
