import { useState } from "react";
import { getJson } from "./api.js";
import { JOIN_KEY, SHARE_HOURS } from "./constants.js";

const HOW_LONG = `Friends can add dishes for the next ${SHARE_HOURS} hours.`;

export default function Share({ token }) {
  const [link, setLink] = useState("");
  const [message, setMessage] = useState("");

  async function share() {
    setMessage("");
    try {
      const guest = await getJson("/api/cart/share", { token, method: "POST" });
      const newLink = `${location.origin}/#${JOIN_KEY}=${guest.token}`;
      setLink(newLink);
      await navigator.clipboard.writeText(newLink).then(
        () => setMessage(`Link copied. ${HOW_LONG}`),
        () => setMessage(`Copy this link. ${HOW_LONG}`),
      );
    } catch (error) {
      setMessage(error.message);
    }
  }

  return (
    <div className="share">
      <button className="quiet" onClick={share}>Share cart with friends</button>
      {message && <p role="status">{message}</p>}
      {link && (
        <input
          aria-label="Link to your cart"
          value={link}
          readOnly
          onFocus={(event) => event.target.select()}
        />
      )}
    </div>
  );
}
