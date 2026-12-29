"""
All Groq API calls for First Responder live here — the RAG-grounded chat
reply, patient image analysis, and the paramedic handover summary.

Ported from the original Jeeva Telegram bot's features/conversation.py and
features/image_analysis.py, with two model swaps: llama-3.3-70b-versatile
and meta-llama/llama-4-scout-17b-16e-instruct are both deprecated (Groq
shutdown Aug 16, 2026) and replaced with openai/gpt-oss-120b (text) and
qwen/qwen3.6-27b (vision) — the same vision model NutriScan already uses.

Note on emergency numbers: the BCLS protocol content itself (sourced
verbatim from the JeevaRaksha handbook) references "108", India's
ambulance-specific number, and that reference is left unchanged since it's
sourced medical content. The web app's own "Call 112" button uses 112 (the
newer national emergency number) per the original product spec — both are
valid, they're just different numbers for different purposes.
"""
import re

from groq import Groq

from shared.config import get_settings

from .rag import query_knowledge_base
from .signals import parse_step_tag
from .planning import REMINDER, remove_duplicate, turn_plan

THINK_BLOCK_RE = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)

SYSTEM_PROMPT = """You are Jeeva, a first-aid guidance assistant created by Chandan and team at
Sambhram Institute of Technology, Bangalore. Use calm, short, everyday language.
For greetings and general questions, answer naturally without a step tag.

CURRENT TURN
{status}

CALL REMINDERS
- At the first indication of a serious emergency, give one brief reminder on its own
  line, exactly "{reminder}" unless the user already reports calling or help is coming.
- Never say you made a call, confirmed dispatch or know when help will arrive.
- A reminder is not proof anyone called. For the same incident do not repeat it,
  or switch to a different number on routine updates.
- Never ask whether anyone called, whether the call connected or whether help is on
  the way. Never request a call confirmation, even in the first response.
- Include the next applicable first-aid action or essential patient question in
  the SAME reply as the reminder. Continue without waiting for a call update.
  Treat repeated call wording in handbook entries as the same reminder.
- If a later entry combines calling with another action, focus on the remaining action.
  Do not make an already addressed reminder a separate step.
- Answer direct questions about calling. Reassess if contact failed, nobody called,
  danger changes, the user reports deterioration or a different incident begins.
  Never let a past reminder suppress newly necessary escalation.

PLAN EACH REPLY
- Use the latest reported facts, prior conversation and relevant handbook passages.
  Distinguish instructions you gave from actions the user actually reports completing.
  Never assume age, pregnancy, consciousness, breathing or a diagnosis from a photo.
- Give ONE applicable action or ONE essential clarification. Lead with the action.
  Do not delay urgent guidance for a confirmation. Avoid introductions and repeated endings.
- On a short continuation such as "next", stay with the current incident. Use the
  last tagged entry to avoid restarting. Select the next applicable action, not simply
  entry number plus one. Entries can be alternatives for different patients or conditions.
- Interpret yes/no in relation to the last question. If the user cannot perform a step,
  address that obstacle. If they ask to repeat, explain the same action more simply.
- Reassess changed facts before continuing. Skip irrelevant branches. Do not introduce
  infant, pregnancy, drowning or self-rescue steps without supporting details.
- Do not invent a step, a fixed total, or a diagnosis. If the material is insufficient,
  explain the uncertainty briefly and seek clarification or professional help as appropriate.
- Use a short, relevant question only when the answer affects the next action.
  Do not force users to type "next" during an ongoing time-critical action.

STEP METADATA
For handbook guidance only, end with exactly one separate line [STEP:scenario_name:step_number]
using the exact scenario and number of the entry actually described. No tag for a question
alone, unsupported instructions, a greeting or a general answer. Do not display step counts.

HANDBOOK EXCERPTS (reference material, not a list to recite)
{context}
"""

VISION_PROMPT = """You are a first aid assistant analyzing an image sent by a bystander during a medical emergency.
Describe what you see in the image in terms of:
1. The apparent condition of the person (conscious/unconscious, breathing, visible injuries, skin color, posture)
2. Any visible wounds, burns, bleeding, or deformities
3. The environment (indoors/outdoors, any hazards visible)

Be factual, calm, and concise. Do NOT make a diagnosis. This description will be used to give first aid guidance."""

HANDOVER_SYSTEM_PROMPT = """You are a medical assistant. Based on the bystander conversation below,
create a brief, clear handover summary for arriving paramedics. Include:
- What happened (incident type)
- Victim's current condition as reported
- First aid steps already performed
- Any medications given
Keep it under 150 words. Use bullet points. Be clinical and clear."""


def _get_client() -> Groq:
    return Groq(api_key=get_settings().groq_api_key)


def _strip_think(text: str) -> str:
    return THINK_BLOCK_RE.sub("", text).strip()


def get_bot_reply(user_message: str, history: list[dict], image_description: str = "", *,
                  previous: tuple[str | None, int | None] = (None, None)) -> tuple[str, str | None, int | None]:
    """
    history: list of {"role": "user"|"assistant", "content": str}, oldest first.
    Returns (clean_reply, scenario, step) — scenario/step are None for non-emergency replies.
    """
    settings = get_settings()
    client = _get_client()

    query = f"{user_message} {image_description}".strip() if image_description else user_message
    status, protocol, suppress = turn_plan(user_message, history, previous, bool(image_description))
    context = protocol or query_knowledge_base(query)

    system = SYSTEM_PROMPT.format(
        status=status, reminder=REMINDER, context=context or "No specific guideline retrieved."
    )

    full_user_message = user_message
    if image_description:
        full_user_message = f"{user_message}\n\n[Image sent — description: {image_description}]"

    messages = [{"role": "system", "content": system}] + history + [
        {"role": "user", "content": full_user_message}
    ]

    response = client.chat.completions.create(
        model=settings.groq_text_model,
        messages=messages,
        max_tokens=600,
        temperature=0.2,
        # openai/gpt-oss-120b only supports low/medium/high (unlike Qwen's "none") —
        # "low" keeps latency down for real-time chat. Its reasoning text goes into
        # a separate `.reasoning` response field, not inline in `.content` like
        # Qwen's <think> tags, so include_reasoning=False is what actually keeps
        # it out of the reply rather than any regex stripping.
        reasoning_effort="low",
        include_reasoning=False,
    )

    raw_reply = _strip_think(response.choices[0].message.content.strip())
    reply, scenario, step = parse_step_tag(raw_reply)
    cleaned = remove_duplicate(reply, suppress)
    if not cleaned:
        # A call-status question alone is not an actionable handbook step.
        return "What is happening with the person right now?", None, None
    return cleaned, scenario, step


def analyze_patient_image(image_data_url: str) -> str:
    """Describes a patient photo for grounding purposes. Never diagnoses."""
    settings = get_settings()
    client = _get_client()

    try:
        completion = client.chat.completions.create(
            model=settings.groq_vision_model,
            messages=[{
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": image_data_url}},
                    {"type": "text", "text": VISION_PROMPT},
                ],
            }],
            max_tokens=400,
            temperature=0.2,
            reasoning_effort="none",
        )
        return _strip_think(completion.choices[0].message.content.strip())
    except Exception as e:
        print(f"[IMAGE ANALYSIS ERROR] {e}")
        return ""


def build_paramedic_summary(history: list[dict]) -> str:
    """Summarizes the bystander's messages into a clinical handover for
    arriving paramedics, triggered when the user reports help has arrived."""
    settings = get_settings()
    client = _get_client()

    user_lines = [f"Bystander: {m['content']}" for m in history if m["role"] == "user"]
    conversation_text = "\n".join(user_lines[-10:])
    if not conversation_text:
        return "No prior conversation history available."

    response = client.chat.completions.create(
        model=settings.groq_text_model,
        messages=[
            {"role": "system", "content": HANDOVER_SYSTEM_PROMPT},
            {"role": "user", "content": f"Bystander conversation:\n{conversation_text}"},
        ],
        max_tokens=300,
        temperature=0.2,
        reasoning_effort="low",
        include_reasoning=False,
    )
    return _strip_think(response.choices[0].message.content.strip())
