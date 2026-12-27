import json
import logging

import pytest

from app.core.logs import JsonFormatter
from tests.helpers import (
    PASSWORD,
    client,
    eval_token,
    get,
    get_me,
    headers,
    login,
    logout,
    new_email,
    new_token,
    patch_me,
    signup,
)


@pytest.fixture
def logs(caplog):
    caplog.handler.setFormatter(JsonFormatter())
    caplog.set_level(logging.INFO, logger="app")

    def read():
        return [json.loads(line) for line in caplog.text.splitlines() if line.startswith("{")]

    return read


def named(entries, message):
    return [entry for entry in entries if entry["message"] == message]


def test_request_log_links_everything_in_one_request(logs):
    token = eval_token().json()["token"]
    user_id = get_me(token).json()["id"]
    response = get(token, "/api/dishes", max_price=300)
    request_id = response.headers["x-request-id"]
    entries = [entry for entry in logs() if entry["request_id"] == request_id]
    search, request = entries
    assert search["message"] == "dishes_searched"
    assert search["filters"] == ["max_price"]
    assert search["total"] == response.json()["total"]
    assert request["message"] == "request_finished"
    assert (request["method"], request["path"]) == ("GET", "/api/dishes")
    assert (request["status"], request["user_id"]) == (200, user_id)
    assert request["duration_ms"] > 0


def test_every_request_gets_its_own_id():
    ids = {client.get("/healthz").headers["x-request-id"] for _ in range(5)}
    assert len(ids) == 5


def test_account_events_are_logged(logs):
    email = new_email()
    token = signup(email=email).json()["token"]
    login(email)
    login(email, "wrong-password")
    patch_me(token, diet="jain")
    logout(token)
    get_me(token)
    get_me("fake")
    messages = [entry["message"] for entry in logs() if entry["message"] != "request_finished"]
    assert messages == [
        "user_signed_up",
        "user_logged_in",
        "login_failed",
        "profile_updated",
        "user_logged_out",
        "token_rejected",
        "token_rejected",
    ]
    assert [e["reason"] for e in named(logs(), "token_rejected")] == ["revoked", "DecodeError"]
    assert named(logs(), "profile_updated")[0]["changed"] == ["diet"]


def test_logs_contain_no_private_data(logs, caplog):
    email, address = new_email(), "42 Secret Lane"
    token = new_token(email=email, address=address, allergens=["shellfish"])
    login(email, "wrong-password")
    patch_me(token, allergens=["peanut"], address=address)
    get(token, "/api/dishes", query="biryani", exclude_allergens=["soy"])
    signup(email=email)
    assert len(logs()) >= 8
    private = [email, address, token, PASSWORD, "wrong-password", "argon2"]
    for value in [*private, "shellfish", "peanut", "soy", "biryani"]:
        assert value not in caplog.text


def test_unhandled_errors_are_logged_once_and_hidden_from_the_user(logs, monkeypatch):
    def crash(*args):
        raise RuntimeError("database exploded")

    monkeypatch.setattr("app.services.catalogue.list_cities", crash)
    response = client.get("/api/catalogue/cities")
    request_id = response.headers["x-request-id"]
    assert response.status_code == 500
    assert response.json() == {"detail": "Something went wrong", "request_id": request_id}
    (error,) = named(logs(), "unhandled_error")
    assert error["request_id"] == request_id
    assert "database exploded" in error["exception"]
    assert named(logs(), "request_finished")[0]["status"] == 500


def test_log_text_cannot_break_out_of_its_line(logs):
    client.get("/fake%0A%7B%22message%22:%22forged%22%7D", headers=headers("x"))
    assert not named(logs(), "forged")
