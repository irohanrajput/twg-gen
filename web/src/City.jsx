import { useEffect, useState } from "react";
import { getJson } from "./api.js";

const PROFILE_PATH = "/api/users/me";

export default function City({ token, onChange }) {
  const [cities, setCities] = useState([]);
  const [city, setCity] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([getJson("/api/catalogue/cities"), getJson(PROFILE_PATH, { token })])
      .then(([names, user]) => {
        setCities(names);
        setCity(user.profile.city);
      })
      .catch((problem) => setError(problem.message));
  }, [token]);

  async function changeCity(event) {
    setError("");
    try {
      const body = { city: event.target.value };
      const user = await getJson(PROFILE_PATH, { token, body, method: "PATCH" });
      setCity(user.profile.city);
      onChange();
    } catch (problem) {
      setError(problem.message);
    }
  }

  return (
    <>
      {error && <small className="error" role="alert">{error}</small>}
      <select aria-label="Delivery city" value={city} onChange={changeCity} disabled={!city}>
        {cities.map((name) => <option key={name}>{name}</option>)}
      </select>
    </>
  );
}
