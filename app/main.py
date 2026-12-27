from fastapi import FastAPI, status
from fastapi.responses import JSONResponse

from app.core.errors import EmailTaken, InvalidProfile, NotFound
from app.core.logs import RequestLogMiddleware, configure_logging
from app.routes import auth, catalogue, evaluation, restaurants, users

configure_logging()

app = FastAPI(title="Twiggy Genie")
app.add_middleware(RequestLogMiddleware)
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(catalogue.router)
app.include_router(evaluation.router)
app.include_router(restaurants.router)


@app.exception_handler(InvalidProfile)
def invalid_profile(request, error):
    return JSONResponse({"detail": str(error)}, status.HTTP_400_BAD_REQUEST)


@app.exception_handler(EmailTaken)
def email_taken(request, error):
    return JSONResponse({"detail": str(error)}, status.HTTP_409_CONFLICT)


@app.exception_handler(NotFound)
def not_found(request, error):
    return JSONResponse({"detail": str(error)}, status.HTTP_404_NOT_FOUND)


@app.get("/healthz")
def healthz():
    return {"status": "ok"}
