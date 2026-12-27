import { useEffect, useRef, useState } from "react";
import { streamChat, UNAUTHORIZED } from "./api.js";
import Reply from "./Reply.jsx";

const MAX_MESSAGE_LENGTH = 1000;
const EXAMPLES = ["Something spicy under ₹300", "A masala dosa", "A light dinner for two"];
const TOOL_LABELS = {
  search_restaurants: "Searching restaurants",
  get_menu: "Reading the menu",
  add_to_cart: "Updating your cart",
  view_cart: "Checking your cart",
  preview_order: "Preparing your order",
  place_order: "Placing your order",
  track_order: "Checking your order",
  cancel_order: "Cancelling your order",
};

function addEvent(entries, { name, data }) {
  const last = entries.at(-1);
  if (name === "text" && last.type === "text") {
    return [...entries.slice(0, -1), { ...last, text: last.text + data.text }];
  }
  if (name === "tool_result") {
    return [...entries.slice(0, -1), { ...last, ...data }];
  }
  if (name === "text" || name === "tool_call") {
    return [...entries, { type: name, ...data }];
  }
  if (name === "error") {
    return [...entries, { type: name, text: data.message }];
  }
  return entries;
}

function Entry({ entry }) {
  if (entry.type === "text") {
    return <Reply text={entry.text} />;
  }
  if (entry.type === "tool_call") {
    return (
      <details className="tool">
        <summary>
          {TOOL_LABELS[entry.name] ?? entry.name}
          {entry.is_error && <span className="error"> Refused: {entry.result}</span>}
        </summary>
        <pre>{JSON.stringify(entry.arguments, null, 2)}</pre>
        <pre>{JSON.stringify(entry.result, null, 2)}</pre>
      </details>
    );
  }
  return <p className={entry.type}>{entry.text}</p>;
}

export default function Chat({ token, onCart, onSessionEnd }) {
  const [entries, setEntries] = useState([]);
  const [draft, setDraft] = useState("");
  const [isBusy, setIsBusy] = useState(false);
  const conversationId = useRef(null);
  const stream = useRef(null);
  const messages = useRef(null);

  useEffect(() => () => stream.current?.abort(), []);

  async function send(text) {
    const controller = new AbortController();
    stream.current = controller;
    setIsBusy(true);
    setEntries((current) => [...current, { type: "user", text }]);
    messages.current.scrollTop = 0;

    try {
      const body = { message: text, conversation_id: conversationId.current };
      for await (const event of streamChat({ token, body, signal: controller.signal })) {
        if (event.name === "cart") {
          onCart(event.data);
        } else if (event.name === "done") {
          conversationId.current = event.data.conversation_id;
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
      setEntries((current) => [...current, { type: "error", text: error.message }]);
    }
    setIsBusy(false);
  }

  function submit(event) {
    event.preventDefault();
    const text = draft.trim();
    if (text && !isBusy) {
      setDraft("");
      send(text);
    }
  }

  function sendOnEnter(event) {
    if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
      submit(event);
    }
  }

  return (
    <main className="chat">
      <div className="messages" ref={messages} role="log" aria-busy={isBusy} tabIndex="0">
        <div>
          {entries.length === 0 && (
            <div className="welcome">
              <h2>What would you like to eat?</h2>
              {EXAMPLES.map((example) => (
                <button key={example} className="quiet" onClick={() => send(example)}>
                  {example}
                </button>
              ))}
            </div>
          )}
          {entries.map((entry, index) => <Entry key={index} entry={entry} />)}
        </div>
      </div>
      <p className="status" role="status">{isBusy && "Genie is working on it…"}</p>
      <form onSubmit={submit}>
        <textarea
          aria-label="Message to Genie"
          placeholder="What are you craving?"
          rows="1"
          maxLength={MAX_MESSAGE_LENGTH}
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          onKeyDown={sendOnEnter}
          autoFocus
        />
        <button disabled={isBusy || !draft.trim()}>Send</button>
      </form>
    </main>
  );
}
