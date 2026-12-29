"""Validate conversation signals without calling the language model."""
import re

from .knowledge_base import BCLS_KNOWLEDGE_BASE

ARRIVAL_KEYWORDS = [
    "ambulance arrived", "ambulance is here", "help arrived", "paramedics arrived",
    "doctor arrived", "rescue arrived", "emergency team arrived", "ambulance reached",
    "108 arrived", "they arrived", "rescue team is here", "medics arrived",
]

# Handover clears stored history. Accept standalone confirmations only.
_ARRIVAL = re.compile(
    r"(?:(?:the|an|our) )?(?:"
    + "|".join(re.escape(phrase) for phrase in ARRIVAL_KEYWORDS)
    + r"|(?:ambulance|doctor|help|rescue team) has arrived|(?:paramedics|medics) have arrived)"
    + r"(?: now)?[.!]*"
)


def is_arrival_message(text: str) -> bool:
    return bool(_ARRIVAL.fullmatch(" ".join(text.casefold().split())))


_VALID_STEPS = {(row["scenario"], str(row["step"])) for row in BCLS_KNOWLEDGE_BASE}
_TAG = re.compile(r"\[\s*step\s*:\s*([^:\]\n]*)\s*:\s*([^\]\n]*)\]", re.I)


def parse_step_tag(reply: str) -> tuple[str, str | None, int | None]:
    """Only one final tag may select a handbook step."""
    reply = reply.strip()
    tags = list(_TAG.finditer(reply))
    clean = _TAG.sub("", reply).strip()
    if clean and len(tags) == 1 and tags[0].end() == len(reply):
        scenario, step = (part.strip().lower() for part in tags[0].groups())
        if (scenario, step) in _VALID_STEPS:
            return clean, scenario, int(step)
    return clean, None, None
