from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

PASSWORD = "correct-password"
EVAL_PROFILE = {"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 500}


def new_email():
    return f"{uuid4()}@example.com"


def signup(**changes):
    body = {
        "email": new_email(),
        "password": PASSWORD,
        "address": "12 MG Road",
        "city": "Bengaluru",
        "diet": "veg",
        "allergens": ["peanut", "dairy"],
    }
    return client.post("/api/auth/signup", json=body | changes)


def new_token(**changes):
    return signup(**changes).json()["token"]


def login(email, password=PASSWORD):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def eval_token(**changes):
    return client.post("/api/eval/token", json=EVAL_PROFILE | changes)


def headers(token):
    return {"Authorization": f"Bearer {token}"}


def logout(token):
    return client.post("/api/auth/logout", headers=headers(token))


def get_me(token):
    return client.get("/api/users/me", headers=headers(token))


def patch_me(token, **changes):
    return client.patch("/api/users/me", headers=headers(token), json=changes)


def get(token, path, **params):
    return client.get(path, headers=headers(token), params=params)
