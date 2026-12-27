import re

from app.core.constants import MessageType

ID = re.compile(r"\b[DR]\d+\b")
CITATION = re.compile(r"\s*\[[DR][\d, DR]*\]")
UNFINISHED_CITATION = re.compile(r"\s*(\[([DR][\d, DR]*)?)?$")


def hide_citations(text: str) -> str:
    return UNFINISHED_CITATION.sub("", CITATION.sub("", text))


def find_ids(text: str) -> set[str]:
    return set(ID.findall(text))


def find_unknown_ids(cited_ids: set[str], messages: list[dict]) -> set[str]:
    known_ids = set()
    for message in messages:
        if message["type"] == MessageType.FUNCTION_RESULT:
            known_ids |= find_ids(message["result"][0]["text"])
    return cited_ids - known_ids
