"""Turn planning helpers. A reminder is never evidence of a completed call."""
import re

from .knowledge_base import BCLS_KNOWLEDGE_BASE

REMINDER = "Call 112 now."
_CONTINUE = re.compile(
    r"(?:next(?: step)?|continue|done|ok(?:ay)?|yes|done,? next|what(?:'s| is) next|go on)[.!?]*",
    re.I,
)
# Match only standalone instructions. Never cut part of a conditional or compound sentence.
_CALL = re.compile(
    r"(?:please )?(?:call|dial|ring) (?:112|108|(?:an |the )?ambulance|emergency services)"
    r"(?: (?:now|immediately|right away|for an ambulance))?[.!]*", re.I,
)
# Strip only standalone requests for confirmation, never patient questions or
# instructions about a failed call. Preserve any other sentence on the line.
_CALL_CHECK = re.compile(
    r"(?:^|(?<=[.!?] ))[ \t]*(?:[-*] )?(?:\*\*)?"
    r"(?:(?:have you|has (?:someone|anyone)) (?:already )?(?:called|dialed|dialled)"
    r"|did (?:you|someone|anyone) (?:already )?(?:call|dial)"
    r"|(?:please )?(?:confirm|let me know) (?:that |once |when |if )?you(?:'ve| have)? called)"
    r" (?:112|108|(?:an |the )?ambulance|emergency services)(?: yet)?[?!.]+(?:\*\*)?(?=\s|$)",
    re.I | re.M,
)
_CONFIRMED = re.compile(
    r"(?:(?:i|we)(?: have|'ve)? )?(?:already )?called (?:108|112|(?:an |the )?ambulance|emergency services)"
    r"|(?:the )?ambulance is (?:on the way|coming)|(?:help|ambulance) is on its way", re.I,
)
_PROTOCOLS = {}
for _row in BCLS_KNOWLEDGE_BASE:
    _PROTOCOLS.setdefault(_row["scenario"], []).append(_row)


def _plain(line):
    return line.strip(" \t*-#_")


def _has_reminder(text):
    return any(_CALL.fullmatch(_plain(line)) for line in text.splitlines())


def turn_plan(message, history, previous, has_image=False):
    """Use stored metadata only for a short continuation of an existing case."""
    text = " ".join(message.split())
    current = bool(_CONFIRMED.fullmatch(text.rstrip(".!")))
    follow = not has_image and bool(current or _CONTINUE.fullmatch(text))
    reminded = any(m["role"] == "assistant" and _has_reminder(m["content"]) for m in history)
    confirmed = current or any(
        m["role"] == "user" and _CONFIRMED.fullmatch(m["content"].strip().rstrip(".!"))
        for m in history
    )
    # A yes/no answer can signal a change in condition. Leave escalation intact.
    suppress = follow and text.lower().rstrip(".!?") != "yes" and (confirmed or reminded)
    status = "No recent standalone reminder detected. Use the conversation only. Never ask for call status."
    if reminded:
        status = "A call reminder was already shown. Do not repeat it for this incident."
    if confirmed:
        status = "User reported calling or help on the way. Continue without requesting confirmation."
    scenario, step = previous
    entries = _PROTOCOLS.get(scenario, [])
    if not any(entry["step"] == step for entry in entries):
        return status, "", suppress
    status += f" Last tagged action: {scenario}, handbook entry {step}."
    if not follow:
        return status, "", False
    # These are alternatives, not a mandatory numerical sequence.
    protocol = "\n".join(
        f"[Scenario: {scenario} | Step {row['step']}] {row['title']}: {row['content']}" for row in entries
    )
    return status, protocol, suppress


def remove_duplicate(reply, suppress):
    reply = _CALL_CHECK.sub("", reply).strip()
    if not suppress:
        return reply
    lines = [line for line in reply.splitlines() if not _CALL.fullmatch(_plain(line))]
    remaining = "\n".join(lines).strip()
    # Do not return a blank response or just an internal control tag.
    return remaining if re.search(r"[a-zA-Z]", remaining) else reply
