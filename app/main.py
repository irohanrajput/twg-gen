from fastapi import FastAPI, status
from fastapi.responses import JSONResponse

from app.core.errors import EmailTaken, InvalidProfile
from app.routes import auth, catalogue, evaluation, users

app = FastAPI(title="Twiggy Genie")
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(catalogue.router)
app.include_router(evaluation.router)


@app.exception_handler(InvalidProfile)
def invalid_profile(request, error):
    return JSONResponse({"detail": str(error)}, status.HTTP_400_BAD_REQUEST)


@app.exception_handler(EmailTaken)
def email_taken(request, error):
    return JSONResponse({"detail": str(error)}, status.HTTP_409_CONFLICT)


@app.get("/healthz")
def healthz():
    return {"status": "ok"}
