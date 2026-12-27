import Quantity from "./Quantity.jsx";

function DishInfo({ dish }) {
  return (
    <span className="info">
      <strong>{dish.name}</strong>
      <small>{dish.restaurant} · {dish.eta_minutes} min</small>
    </span>
  );
}

export function DishCard({ dish, quantity, disabled, onAdd, onQuantity }) {
  if (quantity > 0) {
    return (
      <section className="card dish">
        <DishInfo dish={dish} />
        <span className="price"><strong>₹{dish.price}</strong></span>
        <Quantity
          name={dish.name}
          quantity={quantity}
          disabled={disabled}
          onChange={onQuantity}
        />
      </section>
    );
  }
  return (
    <button className="card dish" disabled={disabled} onClick={onAdd}>
      <DishInfo dish={dish} />
      <span className="price">
        <strong>₹{dish.price}</strong>
        <small>Add</small>
      </span>
    </button>
  );
}

export function PreviewCard({ preview, currentCart, disabled, onSend }) {
  const { cart, address } = preview;
  const hasChanged = JSON.stringify(cart.items) !== JSON.stringify(currentCart?.items);
  return (
    <section className="card">
      <strong>Your order</strong>
      <ItemList items={cart.items} />
      <p>Total <strong>₹{cart.total}</strong>, about {cart.eta_minutes} min</p>
      <p className="muted">Deliver to {address}</p>
      {cart.over_budget && <p className="error">This is over your budget.</p>}
      {hasChanged && !disabled ? (
        <button onClick={() => onSend("Preview my order again")}>Cart changed, check again</button>
      ) : (
        <button disabled={disabled} onClick={() => onSend("yes")}>Yes, place order</button>
      )}
    </section>
  );
}

export function ItemList({ items, onQuantity }) {
  return (
    <ul>
      {items.map((item) => (
        <li key={item.dish_id}>
          <span>
            {onQuantity ? item.name : `${item.quantity} × ${item.name}`}
            <small>{item.restaurant_name}</small>
          </span>
          {onQuantity && (
            <Quantity
              name={item.name}
              quantity={item.quantity}
              onChange={(newQuantity) => onQuantity(item.dish_id, newQuantity)}
            />
          )}
          <span>₹{item.price * item.quantity}</span>
        </li>
      ))}
    </ul>
  );
}
