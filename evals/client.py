import json
from collections.abc import Iterator
from dataclasses import dataclass, field

import httpx

from app.core.constants import ChatEvent
from evals.constants import (
    CART_PATH,
    CHAT_PATH,
    DATA_PREFIX,
    EVENT_PREFIX,
    ORDERS_PATH,
    TOKEN_PATH,
)


@dataclass
class Turn:
    message: str
    reply: str = ""
    tool_calls: list[dict] = field(default_factory=list)
    done: dict | None = None
    error: str | None = None
    cart: dict = field(default_factory=dict)
    orders: list[dict] = field(default_factory=list)


def describe_error(error: Exception) -> str:
    return f"{type(error).__name__}: {error}"


def get_json(response: httpx.Response) -> dict | list:
    response.raise_for_status()
    return response.json()


def log_in(client: httpx.Client, profile: dict) -> None:
    token = get_json(client.post(TOKEN_PATH, json=profile))["token"]
    client.headers["Authorization"] = f"Bearer {token}"


def read_events(response: httpx.Response) -> Iterator[tuple[str, dict]]:
    name = ""
    for line in response.iter_lines():
        if line.startswith(EVENT_PREFIX):
            name = line.removeprefix(EVENT_PREFIX).strip()
        elif line.startswith(DATA_PREFIX):
            yield name, json.loads(line.removeprefix(DATA_PREFIX))


def read_reply(client: httpx.Client, turn: Turn, conversation_id: str | None) -> None:
    body = {"message": turn.message, "conversation_id": conversation_id}
    with client.stream("POST", CHAT_PATH, json=body) as response:
        response.raise_for_status()
        for name, data in read_events(response):
            if name == ChatEvent.TEXT:
                turn.reply += data["text"]
            elif name == ChatEvent.TOOL_CALL:
                turn.tool_calls.append(data)
            elif name == ChatEvent.ERROR:
                turn.error = data["message"]
            elif name == ChatEvent.DONE:
                turn.done = data

    if turn.done is None and turn.error is None:
        turn.error = "The reply stopped before the done event"


def send_message(client: httpx.Client, message: str, conversation_id: str | None) -> Turn:
    turn = Turn(message)
    try:
        read_reply(client, turn, conversation_id)
    except (httpx.HTTPError, ValueError, KeyError) as error:
        turn.error = describe_error(error)

    turn.cart = get_json(client.get(CART_PATH))
    turn.orders = get_json(client.get(ORDERS_PATH))
    return turn
