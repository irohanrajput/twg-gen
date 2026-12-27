import { useState } from "react";

export default function Quantity({ name, quantity, disabled, onChange }) {
  const [isSaving, setIsSaving] = useState(false);

  async function change(newQuantity) {
    setIsSaving(true);
    await onChange(newQuantity);
    setIsSaving(false);
  }

  const isDisabled = disabled || isSaving;
  return (
    <span className="quantity">
      <button
        type="button"
        className="quiet"
        aria-label={`One less ${name}`}
        disabled={isDisabled}
        onClick={() => change(quantity - 1)}
      >
        −
      </button>
      <strong aria-live="polite">{quantity}</strong>
      <button
        type="button"
        className="quiet"
        aria-label={`One more ${name}`}
        disabled={isDisabled}
        onClick={() => change(quantity + 1)}
      >
        +
      </button>
    </span>
  );
}
