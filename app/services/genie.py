import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from time import perf_counter
from uuid import UUID

import httpx2
from mcp import Client
from mcp.client.streamable_http import streamable_http_client
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.constants import (
    CHAT_ERROR,
    GAVE_UP,
    GUEST_REFUSED,
    GUEST_TOOLS,
    MAX_ROUNDS,
    MS_PER_SECOND,
    YES_NEEDED,
    YES_NEEDED_HIGH_TOTAL,
    ChatEvent,
    MessageType,
    ToolName,
)
from app.core.logs import log_error, log_event, log_warning
from app.core.prompts import (
    CART_NOTE,
    CITY_RULES,
    GUEST_NOTE,
    LANGUAGE_NOTE,
    NEEDS_REMOVAL_YES,
    NEEDS_YES,
    PROMPT,
    SEARCH_FIRST,
    USUAL_NOTE,
)
from app.mcp.server import mcp_app
from app.models.users import Profile, User
from app.services.catalogue import list_cities
from app.services.chats import load_messages, save_messages, trim_history
from app.services.citations import find_ids, find_unknown_ids, hide_citations
from app.services.favourites import has_ordered
from app.services.meals import describe_time
from app.services.model import ModelReply, ask_model
from app.services.preferences import USER_PROFILE_TOOL, use_user_profile


@asynccontextmanager
async def twiggy_tools(token: str):
    """Connect to the app's own MCP server as this user, without going over the network."""
    async with httpx2.AsyncClient(
        transport=httpx2.ASGITransport(app=mcp_app),
        headers={"Authorization": f"Bearer {token}"},
    ) as http_client:
        async with Client(
            streamable_http_client(settings.mcp_url, http_client=http_client)
        ) as client:
            yield client


async def list_tools(token: str) -> list[dict]:
    async with twiggy_tools(token) as client:
        tools = (await client.list_tools()).tools
    return [
        {
            "type": "function",
            "name": tool.name,
            "description": tool.description,
            "parameters": tool.input_schema,
        }
        for tool in tools
    ]


async def use_tool(token: str, name: str, arguments: dict) -> tuple[dict | str, bool]:
    async with twiggy_tools(token) as client:
        result = await client.call_tool(name, arguments)
    if result.is_error:
        return result.content[0].text, True
    return result.structured_content, False


def is_preview(message: dict) -> bool:
    return (
        message["type"] == MessageType.FUNCTION_RESULT
        and message["name"] == ToolName.PREVIEW_ORDER
        and not message["is_error"]
    )


def needs_another_yes(messages: list[dict], call: dict) -> bool:
    """An order needs a reply from the user after the preview, and a high total needs two."""
    if call["name"] != ToolName.PLACE_ORDER:
        return False

    replies = 0
    replies_needed = YES_NEEDED
    for message in reversed(messages):
        if message["type"] == MessageType.USER_INPUT:
            replies += 1
        elif is_preview(message):
            preview = json.loads(message["result"][0]["text"])
            if preview["must_accept_total"]:
                replies_needed = YES_NEEDED_HIGH_TOTAL
            break
    return replies < replies_needed


def needs_removal_yes(messages: list[dict], call: dict) -> bool:
    if call["name"] != ToolName.USER_PROFILE or not call["arguments"].get("remove_allergens"):
        return False

    replies = 0
    for message in reversed(messages):
        if message["type"] == MessageType.USER_INPUT:
            replies += 1
        elif (
            replies == 1
            and message["type"] == MessageType.FUNCTION_CALL
            and message["name"] == ToolName.USER_PROFILE
            and message["arguments"].get("remove_allergens")
            == call["arguments"]["remove_allergens"]
        ):
            return False
    return True


def describe_owner(session: Session, profile: Profile) -> str:
    details = (
        f"Budget: {profile.default_budget or 'not set'}. Likes: {profile.likes or 'not saved'}."
    )
    if has_ordered(session, profile.user_id):
        details += f"\n{USUAL_NOTE}"
    return details


def make_instructions(profile: Profile, cities: list[str], cart: dict, about_user: str) -> str:
    allergens = ", ".join(allergen.code for allergen in profile.allergens) or "none"
    return (
        f"{PROMPT}\n\n"
        f"{CITY_RULES.format(cities=', '.join(cities), city=profile.city)}\n\n"
        f"Diet: {profile.diet}. Allergies: {allergens}.\n"
        f"{about_user}\n"
        f"Time: {describe_time()}.\n"
        f"Current cart: {json.dumps(cart)}"
    )


def make_cart_note(cart: dict) -> str:
    items = ", ".join(f"{item['quantity']} x {item['name']}" for item in cart["items"])
    return CART_NOTE.format(items=items or "nothing")


def elapsed_ms(started_at: float) -> int:
    return round((perf_counter() - started_at) * MS_PER_SECOND)


def format_event(name: str, data: dict) -> str:
    return f"event: {name}\ndata: {json.dumps(data)}\n\n"


async def run_loop(
    session: Session,
    user: User,
    token: str,
    conversation_id: UUID,
    text: str,
    is_guest: bool,
    stats: dict,
) -> AsyncIterator[str]:
    tools = await list_tools(token)
    if is_guest:
        tools = [tool for tool in tools if tool["name"] in GUEST_TOOLS]
        about_user = GUEST_NOTE
    else:
        tools.append(USER_PROFILE_TOOL)
        about_user = describe_owner(session, user.profile)

    cart, _ = await use_tool(token, ToolName.VIEW_CART, {})
    instructions = make_instructions(user.profile, list_cities(session), cart, about_user)

    messages = load_messages(session, conversation_id)
    notes = f"{make_cart_note(cart)}\n{LANGUAGE_NOTE}"
    content = [{"type": "text", "text": text}, {"type": "text", "text": notes}]
    user_message = {"type": MessageType.USER_INPUT, "content": content}
    messages.append(user_message)
    save_messages(session, conversation_id, [user_message])

    for round_number in range(1, MAX_ROUNDS + 1):
        round_started_at = perf_counter()
        reply = ModelReply()
        full_text = ""
        shown_text = ""
        async for piece in ask_model(instructions, trim_history(messages), tools, reply):
            full_text += piece
            visible_text = hide_citations(full_text)
            if len(visible_text) > len(shown_text):
                yield format_event(ChatEvent.TEXT, {"text": visible_text[len(shown_text) :]})
                shown_text = visible_text

        cited_ids = find_ids(full_text)
        stats["cited_ids"].extend(cited_ids)
        unknown_ids = find_unknown_ids(cited_ids, messages)
        if unknown_ids:
            log_warning(
                "unknown_ids_cited", conversation_id=conversation_id, ids=sorted(unknown_ids)
            )
        stats["input_tokens"] += reply.input_tokens
        stats["output_tokens"] += reply.output_tokens

        if cited_ids and unknown_ids == set(cited_ids):
            instructions += f"\n{SEARCH_FIRST}"
            yield format_event(ChatEvent.TEXT, {"text": "\n"})
            continue

        round_start = len(messages)
        messages.extend(reply.messages)
        calls = [
            message for message in reply.messages if message["type"] == MessageType.FUNCTION_CALL
        ]
        log_event(
            "gemini_replied",
            conversation_id=conversation_id,
            round=round_number,
            tools=[call["name"] for call in calls],
            input_tokens=reply.input_tokens,
            output_tokens=reply.output_tokens,
            duration_ms=elapsed_ms(round_started_at),
        )

        for call in calls:
            name, arguments = call["name"], call["arguments"]
            yield format_event(ChatEvent.TOOL_CALL, {"name": name, "arguments": arguments})

            if is_guest and name not in GUEST_TOOLS:
                result, is_error = GUEST_REFUSED, True
            elif needs_another_yes(messages, call):
                result, is_error = NEEDS_YES, True
            elif needs_removal_yes(messages, call):
                result, is_error = NEEDS_REMOVAL_YES, True
            elif name == ToolName.USER_PROFILE:
                result, is_error = use_user_profile(session, user.profile, arguments)
            else:
                result, is_error = await use_tool(token, name, arguments)
            stats["tool_calls"] += 1

            yield format_event(
                ChatEvent.TOOL_RESULT, {"name": name, "result": result, "is_error": is_error}
            )
            messages.append(
                {
                    "type": MessageType.FUNCTION_RESULT,
                    "call_id": call["id"],
                    "name": name,
                    "result": [{"type": "text", "text": json.dumps(result)}],
                    "is_error": is_error,
                }
            )

        # Saved together, so a crash can't leave a tool call without its result.
        save_messages(session, conversation_id, messages[round_start:])
        if not calls:
            return

        cart, _ = await use_tool(token, ToolName.VIEW_CART, {})
        yield format_event(ChatEvent.CART, cart)

    yield format_event(ChatEvent.TEXT, {"text": GAVE_UP})


async def chat(
    session: Session, user: User, token: str, conversation_id: UUID, text: str, is_guest: bool
) -> AsyncIterator[str]:
    started_at = perf_counter()
    user_id = user.id
    stats = {"tool_calls": 0, "input_tokens": 0, "output_tokens": 0, "cited_ids": []}

    try:
        async for event in run_loop(session, user, token, conversation_id, text, is_guest, stats):
            yield event
    except Exception:
        log_error("genie_failed")
        yield format_event(ChatEvent.ERROR, {"message": CHAT_ERROR})

    stats["duration_ms"] = elapsed_ms(started_at)
    log_event("genie_replied", user_id=user_id, conversation_id=conversation_id, **stats)
    yield format_event(ChatEvent.DONE, {"conversation_id": str(conversation_id), **stats})
