import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, status
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.core.constants import APP_NAME
from app.core.errors import EmailTaken, InvalidInput, NotAllowed, NotFound
from app.core.logs import configure_logging
from app.core.middleware import log_requests
from app.mcp.server import mcp, mcp_app
from app.routes import auth, cart, catalogue, chat, evaluation, orders, restaurants, speech, users
from app.services.simulator import run_simulator

WEB_BUILD = Path(__file__).parent.parent / "web" / "dist"

configure_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    simulator = asyncio.create_task(run_simulator())
    async with mcp.session_manager.run():
        yield
        simulator.cancel()


app = FastAPI(title=APP_NAME, lifespan=lifespan)
app.middleware("http")(log_requests)
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(catalogue.router)
app.include_router(evaluation.router)
app.include_router(restaurants.router)
app.include_router(cart.router)
app.include_router(orders.router)
app.include_router(chat.router)
app.include_router(speech.router)


@app.exception_handler(InvalidInput)
def invalid_input(request, error):
    return JSONResponse({"detail": str(error)}, status.HTTP_400_BAD_REQUEST)


@app.exception_handler(EmailTaken)
def email_taken(request, error):
    return JSONResponse({"detail": str(error)}, status.HTTP_409_CONFLICT)


@app.exception_handler(NotAllowed)
def not_allowed(request, error):
    return JSONResponse({"detail": str(error)}, status.HTTP_409_CONFLICT)


@app.exception_handler(NotFound)
def not_found(request, error):
    return JSONResponse({"detail": str(error)}, status.HTTP_404_NOT_FOUND)


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


if WEB_BUILD.exists():
    app.mount("/assets", StaticFiles(directory=WEB_BUILD / "assets"))

    @app.get("/", include_in_schema=False)
    def web_page():
        return FileResponse(WEB_BUILD / "index.html")


app.mount("/", mcp_app)
