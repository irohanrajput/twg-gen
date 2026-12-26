from fastapi import FastAPI

app = FastAPI(title="Twiggy Genie")


@app.get("/healthz")
def healthz():
    return {"status": "ok"}
