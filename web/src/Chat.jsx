import { useEffect, useImperativeHandle, useRef, useState } from "react";
import { streamChat, UNAUTHORIZED } from "./api.js";
import { PreviewCard } from "./Cards.jsx";
import { ChatEvent, EntryType, Tool } from "./constants.js";
import DishList from "./DishList.jsx";
import Mic from "./Mic.jsx";
import { OrderCard } from "./Orders.jsx";
import Reply from "./Reply.jsx";

const MAX_MESSAGE_LENGTH = 1000;
const CONTINUE_MESSAGE = "Preview my order";
const MEALS = [
  { firstHour: 19, examples: ["Something good for dinner", "Something spicy under ₹300", "A light dinner for two"] },
  { firstHour: 16, examples: ["An evening snack", "Pani puri", "Something sweet"] },
  { firstHour: 11, examples: ["Something good for lunch", "A veg thali", "Biryani under ₹300"] },
  { firstHour: 5, examples: ["Something good for breakfast", "A masala dosa", "Something healthy"] },
];
const TOOL_LABELS = {
  [Tool.SEARCH_RESTAURANTS]: "Searching restaurants",
  [Tool.GET_MENU]: "Reading the menu",
  [Tool.ADD_TO_CART]: "Updating your cart",
  [Tool.VIEW_CART]: "Checking your cart",
  [Tool.PREVIEW_ORDER]: "Preparing your order",
  [Tool.PLACE_ORDER]: "Placing your order",
  [Tool.TRACK_ORDER]: "Checking your order",
  [Tool.CANCEL_ORDER]: "Cancelling your order",
  [Tool.USER_PROFILE]: "Checking your profile",
};

const ORDER_TOOLS = [Tool.PLACE_ORDER, Tool.CANCEL_ORDER];

function getExamples() {
  const hour = new Date().getHours();
  const meal = MEALS.find(({ firstHour }) => hour >= firstHour) ?? MEALS[0];
  return meal.examples;
}

function findDishes({ name, result }) {
  if (name === Tool.SEARCH_RESTAURANTS) {
    return result.items.flatMap((restaurant) =>
      restaurant.top_dishes.map((dish) => ({ ...dish, restaurant: restaurant.name })),
    );
  }
  if (name === Tool.GET_MENU) {
    return result.items.map((dish) => ({ ...dish, restaurant: result.restaurant.name }));
  }
  if (name === Tool.USER_PROFILE) {
    return result.usual_dishes;
  }
  return [];
}

function addEvent(entries, { name, data }) {
  const last = entries.at(-1);
  if (name === ChatEvent.TEXT && last.type === EntryType.TEXT) {
    return [...entries.slice(0, -1), { ...last, text: last.text + data.text }];
  }
  if (name === ChatEvent.TOOL_RESULT) {
    return [...entries.slice(0, -1), { ...last, ...data }];
  }
  if (name === ChatEvent.TEXT) {
    return [...entries, { type: EntryType.TEXT, ...data }];
  }
  if (name === ChatEvent.TOOL_CALL) {
    return [...entries, { type: EntryType.TOOL_CALL, ...data }];
  }
  if (name === ChatEvent.ERROR) {
    return [...entries, { type: EntryType.ERROR, text: data.message }];
  }
  return entries;
}

function ToolCard({ entry, cart, orders, disabled, onSend }) {
  if (entry.is_error || !entry.result) {
    return null;
  }
  if (entry.name === Tool.PREVIEW_ORDER) {
    return (
      <PreviewCard
        preview={entry.result}
        currentCart={cart}
        disabled={disabled}
        onSend={onSend}
      />
    );
  }
  if (entry.name === Tool.PLACE_ORDER) {
    const order = orders.find((current) => current.id === entry.result.id);
    return <OrderCard order={order ?? entry.result} />;
  }
  return null;
}

function Entry({ entry, cart, orders, isBusy, isAnswered, isGuest, onSend, cartActions }) {
  if (entry.type === EntryType.TEXT) {
    return <Reply text={entry.text} />;
  }
  if (entry.type === EntryType.TOOL_CALL) {
    return (
      <>
        <details className="tool">
          <summary>
            {TOOL_LABELS[entry.name] ?? entry.name}
            {entry.is_error && <span className="error"> Refused: {entry.result}</span>}
          </summary>
          <pre>{JSON.stringify(entry.arguments, null, 2)}</pre>
          <pre>{JSON.stringify(entry.result, null, 2)}</pre>
        </details>
        <ToolCard
          entry={entry}
          cart={cart}
          orders={orders}
          disabled={isBusy || isAnswered}
          onSend={onSend}
        />
      </>
    );
  }
  if (entry.type === EntryType.DISHES) {
    return (
      <DishList
        dishes={entry.dishes}
        cart={cart}
        disabled={isBusy}
        isGuest={isGuest}
        onContinue={() => onSend(CONTINUE_MESSAGE)}
        cartActions={cartActions}
      />
    );
  }
  return <p className={entry.type}>{entry.text}</p>;
}

export default function Chat({
  ref,
  token,
  cart,
  orders,
  isGuest = false,
  onCart,
  cartActions,
  onOrderChange,
  onSessionEnd,
}) {
  const [entries, setEntries] = useState([]);
  const [draft, setDraft] = useState("");
  const [isBusy, setIsBusy] = useState(false);
  const conversationId = useRef(null);
  const stream = useRef(null);
  const seenDishes = useRef(new Map());
  const messages = useRef(null);
  const messageBox = useRef(null);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const typedText = useRef("");

  useEffect(() => () => stream.current?.abort(), []);

  function getSuggestedDishes(citedIds, cartItems) {
    const cartIds = cartItems.map((item) => item.dish_id);
    return [...new Set(citedIds)]
      .filter((id) => seenDishes.current.has(id) && !cartIds.includes(id))
      .map((id) => seenDishes.current.get(id));
  }

  async function send(text) {
    const controller = new AbortController();
    stream.current = controller;
    setIsBusy(true);
    setEntries((current) => [...current, { type: EntryType.USER, text }]);
    messages.current.scrollTop = 0;
    let cartItems = cart?.items ?? [];

    try {
      const body = { message: text, conversation_id: conversationId.current };
      for await (const event of streamChat({ token, body, signal: controller.signal })) {
        if (event.name === ChatEvent.CART) {
          onCart(event.data);
          cartItems = event.data.items;
        } else if (event.name === ChatEvent.TOOL_RESULT && !event.data.is_error) {
          findDishes(event.data).forEach((dish) => seenDishes.current.set(dish.id, dish));
          if (ORDER_TOOLS.includes(event.data.name)) {
            onOrderChange();
          }
        } else if (event.name === ChatEvent.DONE) {
          conversationId.current = event.data.conversation_id;
          const dishes = getSuggestedDishes(event.data.cited_ids, cartItems);
          setEntries((current) => [...current, { type: EntryType.DISHES, dishes }]);
        }
        setEntries((current) => addEvent(current, event));
      }
    } catch (error) {
      if (controller.signal.aborted) {
        return;
      }
      if (error.status === UNAUTHORIZED) {
        onSessionEnd();
      }
      setEntries((current) => [...current, { type: EntryType.ERROR, text: error.message }]);
    }
    setIsBusy(false);
  }

  useImperativeHandle(ref, () => ({
    continueOrder() {
      if (!isBusy) {
        send(CONTINUE_MESSAGE);
      }
    },
  }));

  function submit(event) {
    event.preventDefault();
    const text = draft.trim();
    if (text && !isBusy && !isSpeaking) {
      setDraft("");
      send(text);
    }
  }

  function startSpeaking() {
    typedText.current = draft;
    setIsSpeaking(true);
  }

  function showSpeech(text) {
    setDraft(`${typedText.current} ${text}`.trim().slice(0, MAX_MESSAGE_LENGTH));
  }

  function endSpeaking() {
    setIsSpeaking(false);
    messageBox.current.focus();
  }

  function sendOnEnter(event) {
    if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
      submit(event);
    }
  }

  const lastUserEntry = entries.findLastIndex((entry) => entry.type === EntryType.USER);

  return (
    <main className="chat">
      <div className="messages" ref={messages} role="log" aria-busy={isBusy} tabIndex="0">
        <div>
          {entries.length === 0 && (
            <div className="welcome">
              <h2>What would you like to eat?</h2>
              {getExamples().map((example) => (
                <button key={example} className="quiet" onClick={() => send(example)}>
                  {example}
                </button>
              ))}
            </div>
          )}
          {entries.map((entry, index) => (
            <Entry
              key={index}
              entry={entry}
              cart={cart}
              orders={orders}
              isBusy={isBusy}
              isAnswered={index < lastUserEntry}
              isGuest={isGuest}
              onSend={send}
              cartActions={cartActions}
            />
          ))}
        </div>
      </div>
      <p className="status" role="status">{isBusy && "Genie is working on it…"}</p>
      <form className="composer" onSubmit={submit}>
        <textarea
          ref={messageBox}
          aria-label="Message to Genie"
          placeholder="What are you craving?"
          rows="1"
          maxLength={MAX_MESSAGE_LENGTH}
          value={draft}
          readOnly={isSpeaking}
          onChange={(event) => setDraft(event.target.value)}
          onKeyDown={sendOnEnter}
          autoFocus
        />
        <div className="actions">
          <Mic
            token={token}
            disabled={isBusy}
            onStart={startSpeaking}
            onText={showSpeech}
            onEnd={endSpeaking}
          />
          <button
            className="round"
            aria-label="Send"
            disabled={isBusy || isSpeaking || !draft.trim()}
          >
            <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="2.5">
              <path d="M12 20V5M5 12l7-7 7 7" />
            </svg>
          </button>
        </div>
      </form>
    </main>
  );
}
