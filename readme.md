# Twiggy Genie

Twiggy Genie lets you order food by chatting. You can use the web page, or connect any AI assistant that supports MCP and order from there. Genie searches real menus, respects your diet, allergies and budget, and places an order only after you say yes.

| What | Link |
|---|---|
| Web page | https://twiggy-genie21.vercel.app |
| MCP server | https://twiggy-genie21.vercel.app/mcp |
| API docs | https://twiggy-genie21.vercel.app/docs |

To try it, open the web page and press Log in. The second account below is already filled in. Both use the password `twiggy-demo-2026`:

| Email | Profile |
|---|---|
| `veg@example.com` | Bengaluru, veg, peanut allergy, ₹500 budget |
| `nonveg@example.com` | Mumbai, non-veg, shellfish allergy, ₹1000 budget |

## More pages

| Page | What is in it |
|---|---|
| [ARCHITECTURE.md](ARCHITECTURE.md) | The backend, the MCP server, the AI loop and the database |
| [DECISIONS.md](DECISIONS.md) | Why it is built this way |
| [EVALS_REPORT.md](EVALS_REPORT.md) | Every eval score, what failed and how it was fixed |
| [DEPLOY.md](DEPLOY.md) | Where everything runs |

## Features

| Feature | Status |
|---|---|
| Accounts with a diet, allergies, city and budget | Done |
| Restaurant search, menus, cart and orders | Done |
| MCP server with the 8 tools from the task | Done |
| A ninth tool, `user_profile`, only for Genie in the web chat | Done |
| Chat with Genie, with every tool call shown on the page | Done |
| Dishes, order previews and placed orders shown as cards | Done |
| A yes before every order, and a second one above ₹2,000 or over your budget | Done |
| Live minutes left for every active order | Done |
| Voice input in any language | Done |
| Replies in English or Hinglish, matching your message | Done |
| City menu and clear cart button | Done |
| Picking dishes and quantities on the cards, then continuing with Genie | Done |
| Remembering your usual dishes, what you like and your allergies | Done |
| Suggestions for the time of day | Done |
| Dishes from several restaurants in one order | Done |
| Group orders: friends add dishes from a shared link, without an account | Done |
| Spoken replies, weather suggestions | Not started |

Orders are simulated. They move one step every 30 seconds, so the minutes left drop faster than real time.

## MCP

The server speaks Streamable HTTP at `/mcp`. Every request needs a bearer token, and the token decides whose cart and orders the tools work on.

Get a test token. Each call creates a new user with the profile you send:

```
curl -X POST https://twiggy-genie21.vercel.app/api/eval/token \
  -H "Content-Type: application/json" \
  -d '{"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 500}'
```

It returns `{"token": "..."}`. Use that token to connect an assistant, for example Claude Code:

```
claude mcp add --transport http twiggy https://twiggy-genie21.vercel.app/mcp \
  --header "Authorization: Bearer YOUR_TOKEN"
```

Then ask: "Order me a masala dosa under ₹400." The same token also works for the REST API. [How the token works](ARCHITECTURE.md#tokens) is in the architecture page.

### Tools

| Tool | What it does |
|---|---|
| `search_restaurants` | Finds restaurants in the user's city by dish, restaurant name, cuisine, diet, allergens, price, rating, spice or delivery time |
| `get_menu` | Lists the dishes at a restaurant that are safe for the user |
| `add_to_cart` | Adds a dish from any restaurant or sets its quantity; quantity 0 removes it |
| `view_cart` | Shows the cart, total and delivery time |
| `preview_order` | Checks the cart and returns a confirmation ID, valid for 10 minutes |
| `place_order` | Places the order; needs an unused, unexpired confirmation ID |
| `track_order` | Shows the order's status and the minutes left |
| `cancel_order` | Cancels an order before the restaurant starts preparing it |

### Genie's own tool

In the web chat, Genie has a ninth tool, `user_profile`, that I added so it can remember the user between chats. One tool both reads and changes the profile:

| What it handles | How |
|---|---|
| Allergies | Say "I'm allergic to peanuts" and Genie saves it. Removing one needs a second yes, which code checks |
| Likes | Say "I love spicy food" and Genie saves it as a hint for later suggestions |
| Usual dishes and restaurants | Read only. The app counts the dishes in every order, and Genie sees at most three dishes and two restaurants |

With this, Genie can offer your usual dish when you ask for "something good", and leave out a new allergy from then on. It isn't on the MCP server, because the task names exactly 8 tools, so other assistants don't see it. Friends on a shared cart link don't get it either. [Decisions](DECISIONS.md#8-mcp-tools-and-a-ninth-only-for-genie) and [Architecture](ARCHITECTURE.md#your-usual-and-your-likes) have more.

## Tech stack

| Part | Built with |
|---|---|
| Backend | Python 3.12, FastAPI, SQLAlchemy, Alembic, Pydantic |
| Database | Postgres 17 |
| MCP server | The official MCP Python SDK |
| AI | Gemini 3.5 Flash-Lite, through Google's `google-genai` library |
| Web page | React 19 and Vite |
| Hosting | Docker Compose and Caddy on AWS EC2, and Vercel for the web page |

I didn't use LangGraph or LangChain. Genie isn't a very complicated system, and a framework would have been over-engineering, so I wrote a simple loop. [How the loop works](ARCHITECTURE.md#the-ai-loop).

## [Evals](EVALS_REPORT.md)

Results of the last run on the live server, with all 40 requests from the task's data:

| | Result |
|---|---|
| Passed | 40 of 40 |
| Diet, allergy or order rules broken | 0 |
| Average tool calls per request | 2.0 |
| Average time per message | 2.9 s |
| Cost for all 40 | $0.14 |

The first run ever passed 28. Replies vary, so a run can also score 37 to 39. The report linked in the heading has every score and every failure I looked into. To run them yourself, start the app and use `uv run python -m evals.run`.

## Run it locally

You need Docker and [uv](https://docs.astral.sh/uv/).

```
cp .env.example .env
echo "JWT_SECRET=$(openssl rand -hex 32)" >> .env
# add your Gemini key as GEMINI_API_KEY in .env
docker compose up -d --wait postgres
uv run alembic upgrade head
uv run python -m scripts.seed
docker compose up -d --build app
```

The page and the API are then at `http://localhost:8100`. `.env.example` lists every setting. Run the tests with `uv run pytest`; they use their own `twiggy_test` database.

## AI usage log

| Where | How AI was used |
|---|---|
| Planning, code and docs | An AI coding assistant helped plan, write and review the API, MCP server, Genie, web page, evals and these docs |
| Testing | The assistant ran the tests and evals, and helped find the causes of failures |
| In the product | Genie and voice input run on Gemini 3.5 Flash-Lite |

The design decisions were mine. They are listed in [DECISIONS.md](DECISIONS.md).
