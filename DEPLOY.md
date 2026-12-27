# Where it runs

| Part | Where | Address |
|---|---|---|
| Web page | Vercel | https://twiggy-genie21.vercel.app |
| API, MCP server and Genie | Docker on one AWS EC2 server in Sydney (t4g.small) | https://54-252-102-30.sslip.io |
| Postgres | Docker on the same server, not reachable from the internet | none |
| HTTPS | Caddy on the same server, which also gets the certificate | ports 80 and 443 |
| Gemini | Google's API | called only from the server |

Vercel forwards `/api`, `/mcp`, `/docs` and `/openapi.json` to the EC2 server, so everything works from the Vercel address. The server address also works on its own, page included.

Secrets are in a `.env` file on the server and are not in this repo. Pushing to GitHub doesn't deploy anything.

## Deploying a new version

On the server, copy `.env.example` to `.env`. Set `SITE_HOST` to the hostname, `PUBLIC_URL` to `https://` plus the hostname, and give it its own `POSTGRES_PASSWORD`, `JWT_SECRET` and `GEMINI_API_KEY`. Then:

```bash
export COMPOSE_FILE=docker-compose.yml:docker-compose.prod.yml
docker compose up -d --build --wait postgres
docker compose run --rm --build app alembic upgrade head
docker compose run --rm app python -m scripts.seed
docker compose up -d
```

For the page, run `vercel deploy --prod` in `web/`. The server's hostname is set in `web/vercel.json`.
