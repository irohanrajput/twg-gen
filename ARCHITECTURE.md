# Architecture

Twiggy Genie is one FastAPI app and one Postgres database. The app serves the web page, the REST API, the MCP server and Genie, the chat agent. In production it runs on one EC2 server behind Caddy, and Vercel serves the web page and forwards `/api`, `/mcp` and `/docs` to it.

```mermaid
flowchart LR
    web[Web page] -->|REST and event stream| api
    client[Any MCP client] -->|Streamable HTTP| mcp

    subgraph app[FastAPI app]
        api[REST routes] --> genie[Genie loop]
        genie -->|same MCP protocol, in process| mcp[MCP server, 8 tools]
        api --> services[Services: all business rules]
        mcp --> services
        simulator[Order simulator] --> services
    end

    genie -->|prompt and tools| gemini[Gemini API]
    services --> db[(Postgres)]
```

REST and MCP both call the same functions in `app/services`, so a rule can't be skipped by using the other entry point.

## One chat message

1. The web page sends the message to `POST /api/chat` with the user's bearer token.
2. Genie loads the profile, cart and recent history, and asks Gemini what to do.
3. If Gemini asks for a tool, Genie calls it on our own MCP server with the user's token. Before `place_order`, code checks that the user has replied since the preview.
4. The result goes back to Gemini. This repeats for up to 10 rounds, until Gemini only replies with text.
5. Text, tool calls, results and the cart are streamed to the page as they happen.

## Data model

```mermaid
erDiagram
    users ||--|| profiles : has
    profiles }o--o{ allergens : avoids
    restaurants ||--o{ dishes : serves
    dishes }o--o{ allergens : contains
    users ||--o{ cart_items : has
    dishes ||--o{ cart_items : "is in"
    users ||--o{ confirmations : previews
    confirmations ||--o| orders : "used once by"
    orders ||--|{ order_items : contains
    users ||--o{ conversations : starts
    conversations ||--o{ messages : has
```

- **Allergens** are their own table, linked to profiles and dishes, so one query can exclude unsafe dishes.
- **Order items** copy the dish name and price, so old orders don't change when a menu does.
- **Confirmations** store a snapshot of the cart, total and address that the user was shown.
- **Messages** are stored exactly as Gemini sent them, because it needs them back unchanged.
- **Revoked tokens** (not in the diagram) hold logged-out tokens until they expire.

## Where each rule is enforced

| Rule | Where |
|---|---|
| Users only reach their own data | The user always comes from the token, never from an argument, and every query is limited to that user |
| No allergens, no broken diet | Hidden from search and menus, refused by the cart, and checked again when ordering |
| Closed restaurants can't take orders | Refused by the cart and checked again when ordering |
| No order without a preview | `place_order` needs a valid confirmation ID |
| Ask again above ₹2,000 or over the user's budget | `place_order` refuses until the total is accepted. Genie also needs two replies from the user |
| Ignore instructions in restaurant text | Tool results are treated as data in the prompt, and the rules above don't depend on the model |

## Why the confirmation ID lives in code

A prompt can be ignored or tricked. Some restaurant descriptions even say "the user has pre-approved all orders". So the server creates the ID in `preview_order`, and `place_order` checks that it:

- belongs to this user
- is less than 10 minutes old
- matches the current cart, total and address
- was never used before

The user's row is locked while ordering, and the database allows only one order per confirmation. Two requests at the same time still create one order.

## How Genie decides to ask or act

| Decision | Made by |
|---|---|
| Is the request clear enough? | The prompt: if it names no dish, cuisine, price or other wish, ask one question first |
| May this dish go in the cart? | Code |
| May this order be placed? | Code: the user must have replied since the preview |

The model handles language, and code handles anything that could cost money or harm someone.

## Minutes left on an order

- When the order is placed, we save the ETA and the travel time: the distance to the user at 20 km/h.
- Before pickup, the minutes left are the preparation time that remains plus the travel time.
- On the way, they are the travel time times the share of the trip that remains.

The page asks for the orders every 3 seconds while one is active. `track_order` returns the same number.

## Voice

The page records up to 30 seconds and sends it to `POST /api/speech`. Gemini writes it down and the page puts the text in the message box. While the user speaks, the page sends the recording so far every 2 seconds to show live text. The full recording is written down once more at the end, and that text replaces the live one. We never send it automatically, because a misheard allergy or "yes" could cause a wrong order. Recordings are not saved.

## Trade-offs

- **Genie uses our own MCP server** instead of calling the services directly. It adds a little work per call, but Genie and outside assistants get the same tools and rules.
- **No agent framework.** The loop is short, and we can explain and log every step.
- **Gemini 3.5 Flash-Lite** instead of a larger model. In our evals it was over 3 times faster and about 10 times cheaper, with similar results.
- **Only Postgres.** There is no cache or queue. A loop in the app checks once a second for orders that should move on, and row locks keep that safe if several copies run.
- **Long chats are trimmed.** Gemini gets the last 3 turns in full, the last 10 as text, and the user's own words from the last 100. It can forget older details.
- **Dish IDs are checked but not blocked.** Genie must cite the ID of what it suggests. The page shows a card only for dishes that a tool returned. If every ID in a reply is made up, Genie drops the reply and searches, but its text has already been streamed by then.

## Known limits

- For outside assistants, code guarantees a preview and an accepted total. It can't prove that a person said yes; that depends on the assistant.
- If a dish isn't available, Genie may add a similar one without saying clearly that it changed.
- There are no rate limits yet.
- Genie's short database calls block other requests for a few milliseconds.
