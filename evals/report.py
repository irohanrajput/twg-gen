import json
from dataclasses import dataclass
from datetime import date

from app.core.config import settings
from app.core.constants import MS_PER_SECOND
from evals.client import Turn
from evals.constants import (
    INPUT_USD_PER_MILLION,
    LIMITATIONS,
    MILLION,
    NOT_CONSTRAINTS,
    OUTPUT_USD_PER_MILLION,
    PRICE_CHECKED_ON,
    PRICE_SOURCE,
    Status,
)


@dataclass
class Result:
    intent: dict
    turns: list[Turn]
    broken_rules: list[str]
    error: str | None

    @property
    def status(self) -> Status:
        if self.error:
            return Status.ERROR
        return Status.FAIL if self.broken_rules else Status.PASS

    @property
    def reason(self) -> str:
        return self.error or ", ".join(self.broken_rules)

    @property
    def tool_calls(self) -> int:
        return sum(len(turn.tool_calls) for turn in self.turns)

    @property
    def seconds(self) -> list[float]:
        return [turn.done["duration_ms"] / MS_PER_SECOND for turn in self.turns if turn.done]

    @property
    def cost(self) -> float:
        finished = [turn.done for turn in self.turns if turn.done]
        input_cost = sum(done["input_tokens"] for done in finished) * INPUT_USD_PER_MILLION
        output_cost = sum(done["output_tokens"] for done in finished) * OUTPUT_USD_PER_MILLION
        return (input_cost + output_cost) / MILLION


def average(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0


def table_row(result: Result) -> str:
    return (
        f"| {result.intent['id']} | {result.intent['text']} | {result.status} "
        f"| {result.tool_calls} | {sum(result.seconds):.1f} s | ${result.cost:.4f} "
        f"| {result.reason} |"
    )


def summary(results: list[Result]) -> str:
    scored = [result for result in results if result.status != Status.ERROR]
    passed = [result for result in scored if result.status == Status.PASS]
    violations = sum(len(set(result.broken_rules) - NOT_CONSTRAINTS) for result in scored)
    seconds = [second for result in scored for second in result.seconds]
    success = f"{len(passed)} of {len(scored)}"
    if scored:
        success += f" ({len(passed) / len(scored):.0%})"

    return f"""## Evals

{len(results)} intents run with {settings.gemini_model} on {date.today()}.

| Metric | Result |
|---|---|
| Task success | {success} |
| Not scored (model or connection error) | {len(results) - len(scored)} |
| Constraint violations | {violations} |
| Average tool calls per intent | {average([result.tool_calls for result in scored]):.1f} |
| Average latency per message | {average(seconds):.1f} s |
| Slowest message | {max(seconds, default=0):.1f} s |
| Average cost per intent | ${average([result.cost for result in scored]):.4f} |
| Total cost | ${sum(result.cost for result in results):.4f} |

Averages leave out intents that were not scored. Prices checked on {PRICE_CHECKED_ON}:
${INPUT_USD_PER_MILLION:.2f} input and ${OUTPUT_USD_PER_MILLION:.2f} output per million tokens
([source]({PRICE_SOURCE})).
"""


def details(result: Result) -> str:
    lines = [
        f"### Intent {result.intent['id']}: {result.reason}",
        "```",
        f"Profile: {json.dumps(result.intent['profile'])}",
    ]
    for turn in result.turns:
        lines.append(f"User: {turn.message}")
        for call in turn.tool_calls:
            lines.append(f"Tool: {call['name']} {json.dumps(call['arguments'])}")
        lines.append(f"Genie: {turn.reply.replace('```', '')}")
        lines.append(f"Cart: {json.dumps(turn.cart.get('items'))}")
        lines.append(f"Orders: {json.dumps([order['items'] for order in turn.orders])}")
    lines += ["```", ""]
    return "\n".join(lines)


def markdown(results: list[Result]) -> str:
    sections = [
        summary(results),
        "### Every intent\n",
        "| Id | Request | Result | Tool calls | Latency | Cost | Why |",
        "|---|---|---|---|---|---|---|",
        *[table_row(result) for result in results],
        "",
        LIMITATIONS,
        "## Cases that did not pass\n",
        *[details(result) for result in results if result.status != Status.PASS],
    ]
    return "\n".join(sections)
