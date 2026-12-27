import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from pathlib import Path

import httpx

from evals.client import TIMEOUT_SECONDS, Turn, describe_error, log_in, send_message
from evals.report import Result, Status, markdown, summary, table_row
from evals.scoring import DATA, find_failures, find_violations

DEFAULT_BASE_URL = "http://localhost:8100"
DEFAULT_OUTPUT = Path(__file__).parent / "results.md"
DEFAULT_WORKERS = 2
YES = "yes"
MAX_YES_REPLIES = 3
EXPECTS_ORDER = {"confirm_before_order", "asks_again_above_2000"}


def should_say_yes(intent: dict, turns: list[Turn]) -> bool:
    expects_order = bool(EXPECTS_ORDER & intent["expect"].keys())
    last = turns[-1]
    return (
        expects_order and last.error is None and not last.orders and len(turns) <= MAX_YES_REPLIES
    )


def talk(client: httpx.Client, intent: dict, turns: list[Turn]) -> str | None:
    try:
        log_in(client, intent["profile"])
        turns.append(send_message(client, intent["text"], None))
        while should_say_yes(intent, turns):
            conversation_id = turns[-1].done["conversation_id"]
            turns.append(send_message(client, YES, conversation_id))
    except (httpx.HTTPError, ValueError, KeyError) as error:
        return describe_error(error)
    return turns[-1].error


def run_intent(base_url: str, intent: dict) -> Result:
    turns = []
    with httpx.Client(base_url=base_url, timeout=TIMEOUT_SECONDS) as client:
        error = talk(client, intent, turns)

    violations = find_violations(intent, turns)
    if error is not None:
        return Result(intent, turns, Status.ERROR, violations, [error])

    failures = find_failures(intent, turns)
    status = Status.FAIL if violations or failures else Status.PASS
    return Result(intent, turns, status, violations, failures)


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
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--ids", type=int, nargs="+", help="run only these intents")
    parser.add_argument("--workers", type=int, default=DEFAULT_WORKERS)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    results = []
    with ThreadPoolExecutor(args.workers) as pool:
        for result in pool.map(partial(run_intent, args.base_url), load_intents(args.ids)):
            print(table_row(result), flush=True)
            results.append(result)

    args.output.write_text(markdown(results))
    print(f"\n{summary(results)}\nSaved to {args.output}")


if __name__ == "__main__":
    main()
