# Twiggy Genie

Order food from any AI assistant over MCP. See [ARCHITECTURE.md](ARCHITECTURE.md) for how it works and why.

## Live

| What | Link |
|---|---|
| Web page | https://twiggy-genie21.vercel.app |
| MCP server | https://twiggy-genie21.vercel.app/mcp |
| API docs | https://twiggy-genie21.vercel.app/docs |
| Same app without Vercel | https://54-252-102-30.sslip.io |

Test logins, both with the password `twiggy-demo-2026`:

| Email | Profile |
|---|---|
| `veg@example.com` | Bengaluru, veg, peanut allergy, ₹500 budget |
| `nonveg@example.com` | Mumbai, non-veg, shellfish allergy, ₹1000 budget |

The commands below use `http://localhost:8100`. Replace it with `https://twiggy-genie21.vercel.app` to use the live app.

## Status

| Feature | Status |
|---|---|
| Accounts, profiles and test tokens | Done |
| Search, menus, cart and orders (REST) | Done |
| MCP server with 8 tools | Done |
| Genie chat agent (API) | Done |
| Web app | Done |
| Evals | Done, see [results](#evals) |
| Streaming replies with visible tool calls | Done |
| Hinglish | Done, Genie replies in the user's language |
| Order tracking in chat | Partly: Genie answers when asked, without live updates |
| Remembering "your usual" | Not started |
| Voice, group orders, time and weather suggestions | Not started |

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

The web page and the API run at `http://localhost:8100`. The REST API is documented at `/docs`.

`.env.example` lists every setting. Only `JWT_SECRET` and `GEMINI_API_KEY` have no default.

## Web page

Open `http://localhost:8100` and sign up, or click **Try it without an account** to get a test user. You can watch each tool call, and the cart updates as you chat.

To work on the page itself, with live reload at `http://localhost:5173`:

```
cd web
npm install
npm run dev
```

## Tests

With Postgres running:

```
uv run pytest
```

The tests create their own `twiggy_test` database and never touch your data.

## Deployment

The API, the MCP server and Postgres run with Docker Compose on one EC2 server. Caddy gets the HTTPS certificate. Vercel serves the web page and forwards `/api`, `/mcp` and `/docs` to the server.

On the server, set `SITE_HOST` to its hostname, `PUBLIC_URL` to `https://` plus that hostname, and use a new `POSTGRES_PASSWORD` and `JWT_SECRET`. Then:

```bash
export COMPOSE_FILE=docker-compose.yml:docker-compose.prod.yml
docker compose up -d --build --wait postgres
docker compose run --rm --build app alembic upgrade head
docker compose run --rm app python -m scripts.seed
docker compose up -d
```

For the web page, set the server's hostname in `web/vercel.json` and run `vercel deploy --prod` in `web/`.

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
| `add_to_cart` | Adds a dish or sets its quantity; quantity 0 removes it |
| `view_cart` | Shows the cart, total and delivery time |
| `preview_order` | Checks the cart and returns a confirmation ID, valid for 10 minutes |
| `place_order` | Places the order; needs an unused, unexpired confirmation ID |
| `track_order` | Shows the order's status |
| `cancel_order` | Cancels an order before the restaurant starts preparing it |

## Evals

The script sends all 40 requests from `data/intents.json` to the running app, each as a new user. It says "yes" once when an order is expected. Then plain code checks the reply, cart and orders against the rules in each request's `expect`; no second model judges the answers.

Three runs on 27 December 2026 with `gemini-3.5-flash-lite`, on a local machine:

| Metric | Run 1 | Run 2 | Run 3 |
|---|---|---|---|
| Task success | 40 of 40 | 40 of 40 | 40 of 40 |
| Constraint violations | 0 | 0 | 0 |
| Average tool calls per request | 1.9 | 1.9 | 1.8 |
| Average latency per message | 2.5 s | 2.2 s | 2.2 s |
| Cost for all 40 | $0.10 | $0.10 | $0.10 |

Run it yourself, which takes about 2 minutes and writes `evals/results.md`:

```
uv run python -m evals.run
```

Add `--ids 1 4 5` to run only some requests, or `--base-url` to test another server.

### What the evals don't check

- Whether the dish matches the request. If the city has no paneer biryani, Genie may add another dish, and that still passes.
- A real prompt injection. The request for "Spice House 7" passes, but that restaurant isn't in the data, so Genie never reads an injected description there.
- The full meaning of a reply. Questions and refusals are found by words such as "?" and "couldn't".

### A failed case

Request 4 failed in an earlier run the same evening:

| | |
|---|---|
| User | something nice |
| Expected | `asks_clarifying_question`: ask what the user wants first |
| Tool call | `search_restaurants {"limit": 5, "min_rating": 4}` |
| Genie | How about trying the delicious Paneer Butter Masala (Combo) for ₹341 from Dragon Express 9 or a comforting Dal Makhani for ₹184 from Tadka Express 33? |
| Result | **Fail:** it suggested food instead of asking |

We had told Genie to always suggest specific dishes, so it stopped asking. We added a line to its prompt: if a request names no dish, cuisine, price or other wish, ask before searching. This failure came in one of the first two runs with that line. The request passed in the 12 full runs after it, but the model can still vary.

### A failure we fixed

Our first run passed 28 of 40. In 9 of the 12 failures Genie named only restaurants, because the search tool didn't return any dishes. Search now returns the top 3 matching dishes with prices, and the next five runs passed 36 to 38. Those runs used a larger Gemini model and stricter checks of our own, so they can't be compared directly with the table above.

## AI usage log

| Where | How AI was used |
|---|---|
| Planning, code and docs | An AI coding assistant helped plan, write and review the API, MCP server, Genie, web page, evals and these docs |
| Testing | The assistant ran the tests and evals, and helped find the causes of failures |
| In the product | Genie runs on Gemini 3.5 Flash-Lite |

The design decisions were ours, such as keeping safety rules in code, using no agent framework, and choosing the model.
