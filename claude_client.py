import random

import anthropic

import config


class MissingCredentialError(Exception):
    pass


class GenerationError(Exception):
    pass


DRAFTS_TOOL = {
    "name": "submit_drafts",
    "description": (
        "Submit the batch of Facebook post drafts for the Cameroon/CEMAC financial "
        "literacy Page, one entry per requested slot, in the exact order the slots "
        "were given. Each draft's language and format MUST match its assigned slot."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "drafts": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "text": {
                            "type": "string",
                            "description": (
                                "Full post text in the slot's assigned language, ready "
                                "to publish as-is. No hashtags unless natural. No emoji "
                                "spam."
                            ),
                        },
                        "language": {"type": "string", "enum": config.LANGUAGES},
                        "format": {"type": "string", "enum": config.FORMATS},
                        "topic": {
                            "type": "string",
                            "description": "Short topic label, e.g. 'mobile money transfer fees'.",
                        },
                        "image_suggestion": {
                            "type": ["string", "null"],
                            "description": (
                                "Short text description of a suggested accompanying "
                                "image, for human reference only. Null if none."
                            ),
                        },
                        "needs_review": {
                            "type": "boolean",
                            "description": (
                                "True if this topic could plausibly read as political, "
                                "sensitive, or divisive, even if you judged it safe to "
                                "draft."
                            ),
                        },
                        "needs_review_reason": {
                            "type": ["string", "null"],
                            "description": "One sentence explaining the ambiguity if needs_review is true. Null otherwise.",
                        },
                    },
                    "required": [
                        "text",
                        "language",
                        "format",
                        "topic",
                        "image_suggestion",
                        "needs_review",
                        "needs_review_reason",
                    ],
                    "additionalProperties": False,
                },
            }
        },
        "required": ["drafts"],
        "additionalProperties": False,
    },
    "strict": True,
}


def plan_batch_slots(n):
    """Deterministic language alternation + no-back-to-back format repeats."""
    languages = [config.LANGUAGES[i % len(config.LANGUAGES)] for i in range(n)]

    pool = config.FORMATS.copy()
    random.shuffle(pool)
    formats = []
    for i in range(n):
        choice = pool[i % len(pool)]
        if formats and formats[-1] == choice:
            swap_idx = (i + 1) % len(pool)
            choice, pool[swap_idx] = pool[swap_idx], choice
        formats.append(choice)

    return [{"language": languages[i], "format": formats[i]} for i in range(n)]


def _build_system_prompt():
    return f"""{config.NICHE_TEXT}

{config.GUARDRAILS_TEXT}"""


def _build_user_prompt(recent_posts, slots):
    if recent_posts:
        examples = "\n\n".join(
            f"- ({p.get('likes', 0)} likes, {p.get('comments', 0)} comments, "
            f"{p.get('shares', 0)} shares) {p.get('message', '')}"
            for p in recent_posts[:10]
        )
        examples_block = f"Recent Page posts (for tone/topic reference, most engaging first):\n{examples}\n\n"
    else:
        examples_block = (
            "No recent Page posts are available yet — draft in a natural, practical, "
            "trustworthy tone for the niche described above.\n\n"
        )

    slot_lines = "\n".join(
        f"Slot {i + 1}: language={s['language']}, format={s['format']}"
        for i, s in enumerate(slots)
    )

    return f"""{examples_block}Generate exactly {len(slots)} new drafts, one per slot below. \
Match each slot's language and format exactly. Do not repeat a topic already covered \
in the recent posts above.

{slot_lines}"""


def _call_claude(recent_posts, slots):
    if not config.ANTHROPIC_API_KEY:
        raise MissingCredentialError("ANTHROPIC_API_KEY is not set — see .env.example")

    client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)

    try:
        response = client.messages.create(
            model=config.CLAUDE_MODEL,
            max_tokens=4096,
            system=_build_system_prompt(),
            tools=[DRAFTS_TOOL],
            tool_choice={"type": "tool", "name": "submit_drafts"},
            messages=[{"role": "user", "content": _build_user_prompt(recent_posts, slots)}],
        )
    except anthropic.RateLimitError as e:
        raise GenerationError(f"Anthropic rate limit hit: {e}")
    except anthropic.APIStatusError as e:
        raise GenerationError(f"Anthropic API error ({e.status_code}): {e.message}")
    except anthropic.APIConnectionError as e:
        raise GenerationError(f"Could not reach Anthropic API: {e}")

    tool_block = next((b for b in response.content if b.type == "tool_use"), None)
    if tool_block is None:
        raise GenerationError("Claude did not return a submit_drafts tool call")

    drafts = tool_block.input["drafts"]

    for draft, slot in zip(drafts, slots):
        if draft["language"] != slot["language"] or draft["format"] != slot["format"]:
            draft["needs_review"] = True
            reason = draft.get("needs_review_reason") or ""
            draft["needs_review_reason"] = (reason + " [slot mismatch — verify language/format]").strip()

    return drafts


def generate_drafts(recent_posts, slots):
    return _call_claude(recent_posts, slots)


def regenerate_one(recent_posts, slot):
    drafts = _call_claude(recent_posts, [slot])
    return drafts[0]
