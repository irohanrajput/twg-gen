# Twiggy Genie

Food ordering for AI assistants over MCP.

## Run locally

```
cp .env.example .env
echo "JWT_SECRET=$(openssl rand -hex 32)" >> .env
docker compose up -d postgres
uv run alembic upgrade head
uv run python -m scripts.seed
docker compose up -d --build
```

The API is at `http://localhost:8100` and its docs are at `/docs`.

`uv run pytest` runs the tests. It recreates a separate `twiggy_test` database and never touches `twiggy`.

## Get a test token

```
curl -X POST http://localhost:8100/api/eval/token \
  -H "Content-Type: application/json" \
  -d '{"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 500}'
```

Every call creates a new, isolated user and returns `{"token": "..."}`. Send it as `Authorization: Bearer <token>`.

The request has no address or coordinates, so evaluation users get the address "City centre" and a fixed reference point: the average location of that city's restaurants. Regular users who don't send coordinates get the same point.

| City | Latitude | Longitude |
|---|---:|---:|
| Bengaluru | 12.96801 | 77.5871 |
| Chennai | 13.06893 | 80.27467 |
| Delhi | 28.62248 | 77.21457 |
| Hyderabad | 17.38923 | 78.48036 |
| Mumbai | 19.05897 | 72.87822 |
| Pune | 18.51159 | 73.87447 |

## Allergens

Allergens come from `data/dishes.json`. To add one, tag the dishes there and run the seed again. Alternative names, such as "peanuts" for `peanut`, live in `data/allergen_aliases.json`.


## Catalogue APIs

- GET /api/dishes
- GET /api/restaurants
- GET /api/restaurants/{restaurant_id}
- GET /api/restaurants/{restaurant_id}/menu

All endpoints require authentication.

Search results respect the user's city, diet and allergens.
Additional filters cannot override stored profile restrictions.

The maximum supported ETA search filter is 45 minutes.

Price filters apply to individual dishes.

## Delivery ETA

Evaluation users receive reference coordinates calculated
from the average restaurant coordinates of their city.

Distance is calculated dynamically inside PostgreSQL
using the Haversine formula.

ETA = preparation time + estimated travel time.

The assumed delivery speed is 20 km/h.

Haversine calculates straight-line distance rather than
road distance. This approach avoids external dependencies
and provides deterministic evaluation results.

A production implementation could use a road routing
engine or an external routing API with traffic information.

## Logging

The app writes one JSON object per line to stderr.

Every response has an `X-Request-ID` header. All log lines
from that request carry the same `request_id`.

Each request logs its method, path, status, duration and user ID.
Logins, signups, logouts, rejected tokens, profile changes and
searches are logged as separate events.

Passwords, tokens, emails, addresses, allergens and search text
are never logged. Searches log only the names of the filters used.

Set the level with `LOG_LEVEL` (`DEBUG`, `INFO`, `WARNING` or `ERROR`).

## Cart and orders

- GET /api/cart
- POST /api/cart/items
- PATCH /api/cart/items/{dish_id} (quantity 0 removes the dish)
- DELETE /api/cart
- POST /api/orders/preview
- POST /api/orders
- GET /api/orders
- GET /api/orders/{order_id}
- POST /api/orders/{order_id}/cancel

A cart holds up to 20 items from one open restaurant in the user's city.
Dishes that break the user's diet or allergies are refused.

An order needs the confirmation ID from a preview. It expires after
10 minutes, works once, and is refused if the cart, prices or address
have changed. Totals above ₹2,000 or the user's budget also need
`accept_total: true`.

Orders can be cancelled while PLACED or ACCEPTED. The simulator moves
them one step every `ORDER_STEP_SECONDS`.
