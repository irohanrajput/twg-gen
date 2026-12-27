import { useEffect, useState } from "react";
import { getJson } from "./api.js";

const TRY_IT_DIET = "nonveg";
const TRY_IT_PATH = "/api/eval/token";

function readLogin(form) {
  return Object.fromEntries(new FormData(form));
}

function readSignup(form) {
  const data = new FormData(form);
  return {
    ...Object.fromEntries(data),
    allergens: data.getAll("allergens"),
    default_budget: Number(data.get("default_budget")) || null,
  };
}

function Options({ values }) {
  return values.map((value) => <option key={value}>{value}</option>);
}

export default function Login({ notice, onLogin }) {
  const [choices, setChoices] = useState(null);
  const [message, setMessage] = useState(notice);
  const [isBusy, setIsBusy] = useState(false);

  useEffect(() => {
    Promise.all([
      getJson("/api/catalogue/cities"),
      getJson("/api/catalogue/allergens"),
      getJson("/openapi.json"),
    ])
      .then(([cities, allergens, api]) =>
        setChoices({ cities, allergens, diets: api.components.schemas.Diet.enum }),
      )
      .catch((error) => setMessage(error.message));
  }, []);

  async function getToken(path, body) {
    setIsBusy(true);
    setMessage("");
    try {
      const { token } = await getJson(path, { body });
      onLogin(token);
    } catch (error) {
      setMessage(error.message);
      setIsBusy(false);
    }
  }

  function submitTo(path, readForm) {
    return (event) => {
      event.preventDefault();
      getToken(path, readForm(event.target));
    };
  }

  function tryIt() {
    getToken(TRY_IT_PATH, { diet: TRY_IT_DIET, city: choices.cities[0] });
  }

  return (
    <main className="login">
      <h1>Twiggy Genie</h1>
      <p>Tell Genie what you feel like eating. It orders only after you say yes.</p>
      {message && <p className="error" role="alert">{message}</p>}
      <button onClick={tryIt} disabled={isBusy || !choices}>Try it without an account</button>
      <p className="hint">Uses the task's <code>{TRY_IT_PATH}</code> endpoint</p>

      <details name="account">
        <summary>Log in</summary>
        <form onSubmit={submitTo("/api/auth/login", readLogin)}>
          <label>Email <input name="email" type="email" autoComplete="email" required /></label>
          <label>
            Password
            <input name="password" type="password" autoComplete="current-password" required />
          </label>
          <button disabled={isBusy}>Log in</button>
        </form>
      </details>

      {choices && (
        <details name="account">
          <summary>Create an account</summary>
          <form onSubmit={submitTo("/api/auth/signup", readSignup)}>
            <label>Email <input name="email" type="email" autoComplete="email" required /></label>
            <label>
              Password (at least 8 characters)
              <input name="password" type="password" autoComplete="new-password"
                minLength="8" maxLength="128" required />
            </label>
            <label>City <select name="city"><Options values={choices.cities} /></select></label>
            <label>Delivery address <input name="address" maxLength="300" required /></label>
            <label>Diet <select name="diet"><Options values={choices.diets} /></select></label>
            <fieldset>
              <legend>Allergies</legend>
              {choices.allergens.map((allergen) => (
                <label key={allergen}>
                  <input name="allergens" type="checkbox" value={allergen} />
                  {allergen.replaceAll("_", " ")}
                </label>
              ))}
            </fieldset>
            <label>
              Budget per order in ₹ (optional)
              <input name="default_budget" type="number" min="1" max="100000" />
            </label>
            <button disabled={isBusy}>Create account</button>
          </form>
        </details>
      )}
    </main>
  );
}
