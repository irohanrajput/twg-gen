import { ItemList } from "./Cards.jsx";
import { OrderStatus } from "./constants.js";

const STEPS = [
  OrderStatus.PLACED,
  OrderStatus.ACCEPTED,
  OrderStatus.PREPARING,
  OrderStatus.OUT_FOR_DELIVERY,
  OrderStatus.DELIVERED,
];
const LABELS = {
  [OrderStatus.PLACED]: "Placed",
  [OrderStatus.ACCEPTED]: "Accepted",
  [OrderStatus.PREPARING]: "Preparing",
  [OrderStatus.OUT_FOR_DELIVERY]: "On the way",
  [OrderStatus.DELIVERED]: "Delivered",
  [OrderStatus.CANCELLED]: "Cancelled",
};

export function isActive(order) {
  return order.status !== OrderStatus.DELIVERED && order.status !== OrderStatus.CANCELLED;
}

function Scooter() {
  return (
    <svg viewBox="0 0 32 22" width="32" height="22" fill="none" stroke="currentColor" strokeWidth="2">
      <circle cx="7" cy="17" r="4" />
      <circle cx="25" cy="17" r="4" />
      <path d="M11 17h9l3-13h-4M4 11h11l3 6" />
      <path d="M3 3h9v7H3z" fill="currentColor" />
    </svg>
  );
}

function Trip({ order }) {
  const share = order.travel_minutes ? 1 - order.minutes_left / order.travel_minutes : 0;
  return (
    <div className="trip" aria-hidden="true">
      <small>Restaurant</small>
      <div className="road">
        <span className="rider" style={{ left: `${share * 100}%` }}><Scooter /></span>
      </div>
      <small>Home</small>
    </div>
  );
}

function Progress({ status }) {
  const current = STEPS.indexOf(status);
  return (
    <ol className="steps">
      {STEPS.map((step, index) => (
        <li key={step} className={index <= current ? "reached" : undefined}>{LABELS[step]}</li>
      ))}
    </ol>
  );
}

export function OrderCard({ order }) {
  return (
    <section className="card order">
      <div className="order-title">
        <span>
          <strong>{LABELS[order.status]}</strong>
          <small>{order.restaurant_name} · ₹{order.total}</small>
        </span>
        {isActive(order) && <strong className="eta">{order.minutes_left} min</strong>}
      </div>
      {order.status !== OrderStatus.CANCELLED && <Progress status={order.status} />}
      {order.status === OrderStatus.OUT_FOR_DELIVERY && <Trip order={order} />}
      <details>
        <summary>Order details</summary>
        <ItemList items={order.items} />
        <p className="muted">Deliver to {order.address}</p>
      </details>
      {isActive(order) && <small>Demo: time is sped up</small>}
    </section>
  );
}

export default function Orders({ orders, error }) {
  const activeOrders = orders.filter(isActive);
  return (
    <section>
      {activeOrders.length > 0 && <h2>Your orders</h2>}
      {error && <p className="error" role="alert">{error}</p>}
      {activeOrders.map((order) => <OrderCard key={order.id} order={order} />)}
    </section>
  );
}
