import { createRoot } from "react-dom/client";
import App from "./App.jsx";
import { JOIN_KEY } from "./constants.js";
import Guest from "./Guest.jsx";
import "./style.css";

const guestToken = new URLSearchParams(location.hash.slice(1)).get(JOIN_KEY);
addEventListener("hashchange", () => location.reload());

createRoot(document.getElementById("root")).render(
  guestToken ? <Guest token={guestToken} /> : <App />,
);
