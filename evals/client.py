import json
from collections.abc import Iterator
from dataclasses import dataclass, field
from enum import StrEnum

import httpx

TOKEN_PATH = "/api/eval/token"
CHAT_PATH = "/api/chat"
CART_PATH = "/api/cart"
ORDERS_PATH = "/api/orders"
TIMEOUT_SECONDS = 180


class Event(StrEnum):
    TEXT = "text"
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"
    ERROR = "error"
    DONE = "done"


@dataclass
class Turn:
    message: str
    reply: str = ""
    tool_calls: list[dict] = field(default_factory=list)
    tool_results: list[dict] = field(default_factory=list)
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
        if line.startswith("event:"):
            name = line.removeprefix("event:").strip()
        elif line.startswith("data:"):
            yield name, json.loads(line.removeprefix("data:"))


def read_reply(client: httpx.Client, turn: Turn, conversation_id: str | None) -> None:
    body = {"message": turn.message, "conversation_id": conversation_id}
    with client.stream("POST", CHAT_PATH, json=body) as response:
        response.raise_for_status()
        for name, data in read_events(response):
            if name == Event.TEXT:
                turn.reply += data["text"]
            elif name == Event.TOOL_CALL:
                turn.tool_calls.append(data)
            elif name == Event.TOOL_RESULT:
                turn.tool_results.append(data)
            elif name == Event.ERROR:
                turn.error = data["message"]
            elif name == Event.DONE:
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
