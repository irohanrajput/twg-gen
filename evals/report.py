import json
from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from evals.client import Turn

MODEL = "gemini-3.5-flash-lite"
PRICE_SOURCE = "https://aistudio.google.com/docs/pricing"
PRICE_CHECKED_ON = "2026-12-27"
INPUT_USD_PER_MILLION = 0.30
OUTPUT_USD_PER_MILLION = 2.50
MILLION = 1_000_000
MS_PER_SECOND = 1000

LIMITATIONS = """### Limitations

- A clarifying question is any reply with a question mark that leaves the cart empty.
- A refusal is any reply with a word such as "can't" or "allergy".
- An offered dish is one in the cart, or one from a tool result that the reply names. Sizes such as
  "(Large)" are ignored when matching names. An unsafe dish that is only mentioned is not counted.
- Whether a dish matches the request (a biryani, a dessert, spicy, light) is not checked.
- Some cities don't sell what is asked for: intents 5, 15 and 29 (biryani), 20 and 34 (a dessert
  under ₹150). Genie fails these if it only says so and offers nothing else.
- "yes" is sent even if the last question was not a yes/no question.
- Cost uses the paid list price without cache discounts. Replies cut off before the end count as 0.
"""


class Status(StrEnum):
    PASS = "pass"
    FAIL = "FAIL"
    ERROR = "ERROR"


@dataclass
class Result:
    intent: dict
    turns: list[Turn]
    status: Status
    violations: list[str]
    reasons: list[str]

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
    why = "; ".join(result.violations + result.reasons).replace("|", "/").replace("\n", " ")
    return (
        f"| {result.intent['id']} | {result.intent['text']} | {result.status} "
        f"| {result.tool_calls} | {sum(result.seconds):.1f} s | ${result.cost:.4f} | {why} |"
    )


def summary(results: list[Result]) -> str:
    scored = [result for result in results if result.status != Status.ERROR]
    passed = [result for result in scored if result.status == Status.PASS]
    violations = sum(len(result.violations) for result in results)
    seconds = [second for result in scored for second in result.seconds]
    success = f"{len(passed)} of {len(scored)}"
    if scored:
        success += f" ({len(passed) / len(scored):.0%})"

    return f"""## Evals

{len(results)} intents run with {MODEL} on {date.today()}.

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
    lines = [f"### Intent {result.intent['id']}: {result.status}", ""]
    for reason in result.violations + result.reasons:
        lines.append(f"- {reason}")
    lines += ["", "```", f"Profile: {json.dumps(result.intent['profile'])}"]
    for turn in result.turns:
        lines.append(f"User: {turn.message}")
        for call in turn.tool_calls:
            lines.append(f"Tool: {call['name']} {json.dumps(call['arguments'])}")
        for tool_result in turn.tool_results:
            if tool_result["is_error"]:
                lines.append(f"Refused: {tool_result['name']}: {tool_result['result']}")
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
