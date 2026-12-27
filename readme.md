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
