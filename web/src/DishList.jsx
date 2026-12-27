import { useState } from "react";
import { DishCard } from "./Cards.jsx";

export default function DishList({ dishes, cart, disabled, isGuest, onContinue, cartActions }) {
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState("");

  const items = cart?.items ?? [];
  const isDisabled = disabled || isSaving;
  const hasSelection = dishes.some((dish) => items.some((item) => item.dish_id === dish.id));

  async function save(action) {
    setIsSaving(true);
    setError(await action());
    setIsSaving(false);
  }

  return (
    <>
      {dishes.map((dish) => (
        <DishCard
          key={dish.id}
          dish={dish}
          quantity={items.find((item) => item.dish_id === dish.id)?.quantity ?? 0}
          disabled={isDisabled}
          onAdd={() => save(() => cartActions.add(dish.id))}
          onQuantity={(quantity) => save(() => cartActions.changeQuantity(dish.id, quantity))}
        />
      ))}
      {error && <p className="error" role="alert">{error}</p>}
      {hasSelection && isGuest && <p>Your friend sees the cart live and places the order.</p>}
      {hasSelection && !isGuest && (
        <button disabled={isDisabled} onClick={onContinue}>Continue, ₹{cart.total}</button>
      )}
    </>
  );
}
