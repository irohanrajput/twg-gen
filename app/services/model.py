import json
from collections.abc import AsyncIterator
from dataclasses import dataclass, field

from google import genai

from app.core.config import settings
from app.core.constants import GeminiDelta, GeminiEvent

client = genai.Client(api_key=settings.gemini_api_key)


@dataclass
class ModelReply:
    messages: list[dict] = field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0


async def ask_model(
    instructions: str, history: list[dict], tools: list[dict], reply: ModelReply
) -> AsyncIterator[str]:
    """Yield the text as it arrives and collect the complete reply in `reply`."""
    stream = await client.aio.interactions.create(
        model=settings.gemini_model,
        system_instruction=instructions,
        input=history,
        tools=tools,
        store=False,
        stream=True,
    )
    arguments = ""
    async for event in stream:
        if event.event_type == GeminiEvent.STEP_START:
            message = event.step.model_dump(mode="json", exclude_none=True)
            reply.messages.append(message)
            arguments = ""

        elif event.event_type == GeminiEvent.STEP_DELTA:
            if event.delta.type == GeminiDelta.TEXT:
                if "content" not in message:
                    message["content"] = [{"type": "text", "text": ""}]
                message["content"][0]["text"] += event.delta.text
                yield event.delta.text
            elif event.delta.type == GeminiDelta.THOUGHT_SIGNATURE:
                message["signature"] = event.delta.signature
            elif event.delta.type == GeminiDelta.ARGUMENTS:
                arguments += event.delta.arguments

        elif event.event_type == GeminiEvent.STEP_STOP:
            if arguments:
                message["arguments"] = json.loads(arguments)

        elif event.event_type == GeminiEvent.COMPLETED:
            usage = event.interaction.usage
            reply.input_tokens = usage.total_input_tokens or 0
            reply.output_tokens = (usage.total_output_tokens or 0) + (
                usage.total_thought_tokens or 0
            )

        elif event.event_type == GeminiEvent.ERROR:
            raise RuntimeError(f"Gemini stopped: {event.error.code}")
