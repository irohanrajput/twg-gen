import { useState } from "react";
import { DishCard } from "./Cards.jsx";

export default function DishList({ dishes, cart, disabled, onSend, cartActions }) {
  const [isSaving, setIsSaving] = useState(false);
  const [otherDish, setOtherDish] = useState(null);
  const [error, setError] = useState("");

  const items = cart?.items ?? [];
  const isDisabled = disabled || isSaving;
  const hasSelection = dishes.some((dish) => items.some((item) => item.dish_id === dish.id));

  async function save(action) {
    setIsSaving(true);
    setOtherDish(null);
    setError(await action());
    setIsSaving(false);
  }

  function add(dish) {
    if (items.length > 0 && cart.restaurant_name !== dish.restaurant) {
      setError("");
      setOtherDish(dish);
    } else {
      save(() => cartActions.add(dish.id));
    }
  }

  return (
    <>
      {dishes.map((dish) => (
        <DishCard
          key={dish.id}
          dish={dish}
          quantity={items.find((item) => item.dish_id === dish.id)?.quantity ?? 0}
          disabled={isDisabled}
          onAdd={() => add(dish)}
          onQuantity={(quantity) => save(() => cartActions.changeQuantity(dish.id, quantity))}
        />
      ))}
      {otherDish && items.length > 0 && (
        <section className="card" role="alert">
          <p>
            Your cart has dishes from {cart.restaurant_name}. An order can only come from one
            restaurant.
          </p>
          <button disabled={isDisabled} onClick={() => save(() => cartActions.replace(otherDish.id))}>
            Start a new cart with {otherDish.name}
          </button>
        </section>
      )}
      {error && <p className="error" role="alert">{error}</p>}
      {hasSelection && (
        <button disabled={isDisabled} onClick={() => onSend("Preview my order")}>
          Continue, ₹{cart.total}
        </button>
      )}
    </>
  );
}
