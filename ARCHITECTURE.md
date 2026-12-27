# Architecture

Twiggy Genie is one FastAPI app and one Postgres database. The app serves the web page, the REST API, the MCP server and Genie, the chat agent. [DEPLOY.md](DEPLOY.md) says where it runs, and [DECISIONS.md](DECISIONS.md) says why it is built this way.

```mermaid
flowchart LR
    web[Web page] -->|REST and event stream| api
    client[Any MCP client] -->|Streamable HTTP| mcp

    subgraph app[FastAPI app]
        api[REST routes] --> genie[Genie loop]
        genie -->|same MCP protocol, in process| mcp[MCP server, 8 tools]
        genie -->|user_profile| services[Services: all business rules]
        api --> services
        mcp --> services
        simulator[Order simulator] --> services
    end

    genie -->|prompt and tools| gemini[Gemini API]
    services --> db[(Postgres)]
```

## Backend

| Folder | What it holds |
|---|---|
| `app/routes` | REST endpoints. They read the request, find the user and call a service |
| `app/mcp` | The MCP server and its token check. Tools are as thin as the routes |
| `app/services` | All business rules: search, food safety, cart, orders, delivery times, Genie |
| `app/models` | Database tables |
| `app/schemas` | The shape of requests and responses, with their limits |
| `app/core` | Settings, constants, prompts, logs and errors |

REST and MCP call the same functions in `app/services`, so a rule can't be skipped by using the other entry point.

### Tokens

1. A user signs up, logs in, or calls `POST /api/eval/token`. The server returns a signed token (JWT) that holds the user's ID, an ID for the token itself and an expiry date.
2. The client sends it with every REST and MCP request as `Authorization: Bearer <token>`.
3. The server checks the signature and the expiry, checks that the token hasn't been logged out, and loads the user.
4. Every query is then limited to that user. No endpoint or tool takes a user ID as an argument.

`POST /api/eval/token` takes a diet, allergens, a city and a budget. It creates a new user with that profile each time, so test runs never share a cart.

### Sharing a cart

`POST /api/cart/share` returns a guest token for the owner's cart that works for 2 hours. The page puts it in a link, after the `#`, so the browser doesn't send it to the server when the page loads.

| | Owner | Friend with the link |
|---|---|---|
| Search, see menus, view the cart, add and change dishes | Yes | Yes |
| Chat with Genie | Yes | Yes, in a separate chat |
| Clear the cart, preview, place, track or cancel orders | Yes | No |
| See or change the profile, share the cart, log out the owner | Yes | No |

Every endpoint and tool refuses guest tokens unless it is marked as allowed for guests. Genie also gets only the four guest tools, and isn't told the owner's budget, likes or orders. The owner's diet and allergies still apply to everything a friend adds.

Both pages ask for the cart every 2 seconds. If a friend changes it after the owner saw a preview, the old confirmation no longer matches and the owner has to check the order again.

## MCP server

The server is at `/mcp` and uses Streamable HTTP. It is stateless: it keeps no session between requests, and each one is identified by its token alone. The 8 tools are listed in the [README](readme.md#tools). Genie's ninth tool, `user_profile`, is not on this server.

Each tool opens a database session, finds the user from the token, calls one service function and closes the session. If a service refuses, the tool returns the reason as an error the assistant can read, such as "We can't filter dishes for this allergen: sesame", followed by the allergens it does know.

An order through MCP goes like this:

1. `search_restaurants` returns restaurants, each with its three best-rated matching dishes. Dishes that break the user's diet or allergies are already left out.
2. `add_to_cart` sets how many of a dish the cart should hold.
3. `preview_order` checks the cart and returns a confirmation ID, the total and the address.
4. The assistant shows this to the user and waits for a yes.
5. `place_order` takes the confirmation ID. Above ₹2,000 or over the user's budget, it also needs `accept_total`.

## The AI loop

Genie is a plain Python loop in `app/services/genie.py`. It uses no agent framework. For each message:

1. The page sends the text to `POST /api/chat`.
2. Genie builds the instructions: the fixed prompt, the user's city, diet, allergies, budget and likes, the time in India, and the current cart. It gets the list of tools from the MCP server and adds `user_profile`, its own tool.
3. It sends the instructions, the recent chat and the tools to Gemini, and streams the text to the page as it arrives.
4. If Gemini asks for tools, Genie calls them on the app's own MCP server with the user's token (`user_profile` runs inside the app), saves the results and goes back to step 3.
5. If Gemini asks for no tools, the turn is over. After 10 rounds Genie gives up and says so.

```mermaid
flowchart LR
    message[User message] --> model[Ask Gemini]
    model -->|wants a tool| check{place_order?}
    check -->|no| tool[Call the tool]
    check -->|yes| reply{Has the user replied since the preview?}
    reply -->|yes| tool
    reply -->|no| refuse[Refuse and tell Gemini why]
    tool --> model
    refuse --> model
    model -->|only text| done[Done]
```

### Checks inside the loop

Before `place_order` runs, code counts the user's replies since the last preview. It needs one, or two if the total is above ₹2,000 or over budget.

Removing an allergy works in a similar way. The first request is refused, and Genie asks if the user is sure. It only goes through if Genie asks for the same removal again right after the user's next message.

Genie ends its suggestions with dish IDs, such as `[D0012]`. The server removes them from the text and compares them with the IDs that tools returned in this chat. The page shows cards only for dishes it has seen in a tool result. If every ID in a reply is made up, Genie is told to search first and the loop runs again.

### Who decides what

| Decision | Made by |
|---|---|
| Is the request clear enough? | The prompt: if the user doesn't say what kind of food, ask first. If they have ordered before, suggest dishes and offer their usual instead |
| Which tool to call, and what to say | Gemini |
| May this dish go in the cart? | Code |
| May this order be placed? | Code |

### Your usual and your likes

When an order is placed, `dish_counts` goes up by one for each dish in it. A cancelled order takes that back. If a user who has ordered before asks for food without saying what kind, Genie calls `user_profile` and gets at most three usual dishes and two usual restaurants, never the counts or the order history. Dishes that are unsafe, closed or in another city are left out.

Genie then suggests four dishes from a normal search and asks if the user wants one of their usual dishes again. The counts never change the search order, so new dishes keep showing up. The prompt also tells Genie to offer the usual once per chat and to pick at most two dishes for the user's likes. Code doesn't check those two.

### Chat history

Messages are saved in Postgres exactly as Gemini sent them, because it needs them back unchanged. Gemini gets the last 3 turns in full, the last 10 as text without tool results, and the user's own words from the last 100. In a very long chat it can forget older details.

### The event stream

`/api/chat` streams these events: `text`, `tool_call`, `tool_result`, `cart`, `error` and `done`. To continue a chat, send back the `conversation_id` from `done`:

```
curl -N -X POST http://localhost:8100/api/chat \
  -H "Authorization: Bearer YOUR_TOKEN" -H "Content-Type: application/json" \
  -d '{"message": "Order me a masala dosa under 400"}'
```

## Where each rule is enforced

| Rule | Where |
|---|---|
| Users only reach their own data | The user always comes from the token, and every query is limited to that user |
| No allergens, no broken diet | Hidden from search and menus, refused by the cart, and checked again when ordering |
| Closed restaurants can't take orders | Refused by the cart and checked again when ordering |
| No order without a preview | `place_order` needs a valid confirmation ID |
| Ask again above ₹2,000 or over budget | `place_order` refuses until the total is accepted. Genie also needs two replies from the user |
| Ignore instructions in restaurant text | The prompt says tool results are data, and the rules above don't depend on the model |

`place_order` checks that the confirmation ID belongs to this user, is less than 10 minutes old, was never used, and matches the current cart, total and address. The user's row is locked while ordering, and the database allows one order per confirmation. Two requests at the same moment still create one order.

## Orders and delivery times

Orders are simulated. A loop inside the app checks once a second for orders that should move on, and each step takes 30 seconds.

An order can have dishes from several restaurants and arrives as one delivery. Its delivery time is that of the slowest dish.

When an order is placed, the app saves its total delivery time and its travel time, which is the distance to the user at 20 km/h. Before pickup, the minutes left are the preparation time that remains plus the travel time. On the way, they are the share of the travel time that remains. `track_order` and the page show the same number.

## Voice

The page records up to 30 seconds and sends the audio to `POST /api/speech`, where Gemini writes it down. While the user speaks, the page sends the recording so far about every 2 seconds and shows the text in the message box. When they stop, the full recording is written down once more and replaces that text. The user checks it and presses send. Recordings are not saved.

## Data model

```mermaid
erDiagram
    users ||--|| profiles : has
    profiles }o--o{ allergens : avoids
    restaurants ||--o{ dishes : serves
    dishes }o--o{ allergens : contains
    users ||--o{ dish_counts : "has ordered"
    dishes ||--o{ dish_counts : "is counted in"
    users ||--o{ cart_items : has
    dishes ||--o{ cart_items : "is in"
    users ||--o{ confirmations : previews
    confirmations ||--o| orders : "used once by"
    orders ||--|{ order_items : contains
    users ||--o{ conversations : starts
    conversations ||--o{ messages : has
```

- Allergens are their own table, linked to profiles and dishes, so one query can leave out unsafe dishes.
- Order items copy the dish name, restaurant name and price, so old orders don't change when a menu does.
- `dish_counts` holds how many orders of a user had each dish. Restaurant counts are added up from it.
- Confirmations store the cart, total and address that the user was shown.
- `is_guest` on a conversation keeps the chats of the owner and of friends apart.
- Logged-out tokens are kept in one more table, not shown here, until they expire.

## Trade-offs and known limits

- For outside assistants, code guarantees a preview and an accepted total. It can't prove that a person said yes.
- If a dish isn't available, Genie may add a similar one without saying clearly that it changed.
- If about 15 people message Genie at the same moment, the app runs out of database connections. Those chats can hang for 30 seconds, and some fail.
- If a user removes a dish and adds it again by chat, Genie sometimes adds 2 instead of 1.
- A shared cart link can't be cancelled. It stops working after 2 hours.
- A friend can work out the owner's diet and allergies from the dishes that are refused, and can see when the cart is over the owner's budget.
- One delivery from several restaurants is a simplification. The travel time is the longest single trip, not a route through all of them.
- There are no rate limits yet.
