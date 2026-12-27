# Twiggy Genie

Order food from any AI assistant over MCP.

## Status

| Feature | Status |
|---|---|
| Accounts, profiles and test tokens | Done |
| Search, menus, cart and orders (REST) | Done |
| MCP server with 8 tools | Done |
| Genie chat agent (API) | Done |
| Web app | Not started |
| Evals | Not started |

## Setup

Needs Docker and [uv](https://docs.astral.sh/uv/).

```
cp .env.example .env
echo "JWT_SECRET=$(openssl rand -hex 32)" >> .env
# add your Gemini key as GEMINI_API_KEY in .env
docker compose up -d --wait postgres
uv run alembic upgrade head
uv run python -m scripts.seed
docker compose up -d --build app
```

The app runs at `http://localhost:8100`. The REST API is documented at `/docs`.

## Get a test token

```
curl -X POST http://localhost:8100/api/eval/token \
  -H "Content-Type: application/json" \
  -d '{"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 500}'
```

Each call creates a new user and returns `{"token": "..."}`. The same token works for REST and MCP.

## Connect an assistant

The MCP server is at `http://localhost:8100/mcp` (Streamable HTTP). Send the token as a bearer header.

Claude Code:

```
claude mcp add --transport http twiggy http://localhost:8100/mcp \
  --header "Authorization: Bearer YOUR_TOKEN"
```

MCP Inspector:

```
npx -y @modelcontextprotocol/inspector --web --transport http \
  --server-url http://localhost:8100/mcp \
  --header "Authorization: Bearer YOUR_TOKEN"
```

Then ask: "Order me a masala dosa under ₹400."

## Chat with Genie

```
curl -N -X POST http://localhost:8100/api/chat \
  -H "Authorization: Bearer YOUR_TOKEN" -H "Content-Type: application/json" \
  -d '{"message": "Order me a masala dosa under 400"}'
```

The reply streams as events: `text`, `tool_call`, `tool_result`, `cart`, `error` and `done`. Send the `conversation_id` from `done` to continue the chat.

## MCP tools

| Tool | What it does |
|---|---|
| `search_restaurants` | Finds restaurants in the user's city by dish, cuisine, price, rating, spice or delivery time |
| `get_menu` | Lists the dishes at a restaurant that are safe for the user |
| `add_to_cart` | Adds a dish; quantity 0 removes it |
| `view_cart` | Shows the cart, total and delivery time |
| `preview_order` | Checks the cart and returns a confirmation ID, valid for 10 minutes |
| `place_order` | Places the order; needs an unused, unexpired confirmation ID |
| `track_order` | Shows the order's status |
| `cancel_order` | Cancels an order before the restaurant starts preparing it |
