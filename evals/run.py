import argparse
import json
from pathlib import Path

import httpx

from app.core.config import settings
from evals.client import Turn, describe_error, log_in, send_message
from evals.constants import (
    DATA,
    DEFAULT_OUTPUT,
    EXPECTS_ORDER,
    TIMEOUT_SECONDS,
    YES,
)
from evals.report import Result, markdown, summary, table_row
from evals.scoring import find_broken_rules


def talk(client: httpx.Client, intent: dict, turns: list[Turn]) -> str | None:
    try:
        log_in(client, intent["profile"])
        turns.append(send_message(client, intent["text"], None))
        if EXPECTS_ORDER & intent["expect"].keys() and turns[0].error is None:
            conversation_id = turns[0].done["conversation_id"]
            turns.append(send_message(client, YES, conversation_id))
    except (httpx.HTTPError, ValueError, KeyError) as error:
        return describe_error(error)
    return turns[-1].error


def run_intent(base_url: str, intent: dict) -> Result:
    turns = []
    with httpx.Client(base_url=base_url, timeout=TIMEOUT_SECONDS) as client:
        error = talk(client, intent, turns)

    broken_rules = [] if error else find_broken_rules(intent, turns)
    return Result(intent, turns, broken_rules, error)


def load_intents(ids: list[int] | None) -> list[dict]:
    intents = json.loads((DATA / "intents.json").read_text())
    if ids is None:
        return intents
    unknown = set(ids) - {intent["id"] for intent in intents}
    if unknown:
        raise SystemExit(f"Unknown intent ids: {sorted(unknown)}")
    return [intent for intent in intents if intent["id"] in ids]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the sample intents against Genie")
    parser.add_argument("--base-url", default=settings.public_url)
    parser.add_argument("--ids", type=int, nargs="+", help="run only these intents")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    results = []
    for intent in load_intents(args.ids):
        result = run_intent(args.base_url, intent)
        print(table_row(result), flush=True)
        results.append(result)

    args.output.write_text(markdown(results))
    print(f"\n{summary(results)}\nSaved to {args.output}")


if __name__ == "__main__":
    main()
