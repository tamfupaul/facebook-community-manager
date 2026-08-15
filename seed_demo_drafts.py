"""Seeds fixture data so the review UI is browser-testable with no API keys."""

import db

SOURCE_POSTS = [
    {
        "id": "demo_post_1",
        "message": "3 signes qu'un SMS Mobile Money est une arnaque : numero different de celui de l'operateur, urgence artificielle, demande de code PIN.",
        "created_time": "2026-08-01T09:00:00+0000",
        "likes": 142,
        "comments": 23,
        "shares": 18,
    },
    {
        "id": "demo_post_2",
        "message": "True or false: keeping cash at home is safer than mobile money? We break down the real risks of both.",
        "created_time": "2026-08-03T14:30:00+0000",
        "likes": 98,
        "comments": 31,
        "shares": 12,
    },
    {
        "id": "demo_post_3",
        "message": "Comment epargner 5.000 FCFA par semaine meme avec un petit salaire — 3 astuces simples.",
        "created_time": "2026-08-05T08:15:00+0000",
        "likes": 210,
        "comments": 44,
        "shares": 35,
    },
    {
        "id": "demo_post_4",
        "message": "What's your biggest money worry right now? Drop a comment — we'll answer the top ones next week.",
        "created_time": "2026-08-07T17:00:00+0000",
        "likes": 76,
        "comments": 58,
        "shares": 0,
    },
]

DRAFTS = [
    dict(
        text="3 astuces pour reperer un faux SMS Orange Money avant qu'il ne soit trop tard.",
        language="fr", format="tip", topic="scam detection SMS",
        image_suggestion="Screenshot mockup of a suspicious SMS with red flags circled",
        needs_review=False, needs_review_reason=None, status="pending",
    ),
    dict(
        text="Myth or fact: mobile money agents can see your PIN code when you type it? We break down what agents actually see.",
        language="en", format="myth_bust", topic="mobile money agent privacy",
        image_suggestion=None,
        needs_review=False, needs_review_reason=None, status="pending",
    ),
    dict(
        text="What's the one money habit you wish you'd started 5 years ago? Tell us below.",
        language="en", format="question_poll", topic="savings habits reflection",
        image_suggestion=None,
        needs_review=False, needs_review_reason=None, status="pending",
    ),
    dict(
        text="Awa a failli perdre ses economies en pretant 20.000 FCFA a un 'agent MoMo' qui l'a appelee en urgence. Voici ce qu'elle a fait a la place.",
        language="fr", format="mini_story", topic="scam avoidance mini-story",
        image_suggestion="Simple illustration of a phone with a warning icon",
        needs_review=False, needs_review_reason=None, status="pending",
    ),
    dict(
        text="School fees season is coming — 3 ways to spread the cost without taking on a high-interest loan.",
        language="en", format="seasonal_hook", topic="school fees financial planning",
        image_suggestion=None,
        needs_review=False, needs_review_reason=None, status="pending",
    ),
    dict(
        text="Une nouvelle subvention gouvernementale pour les petites entreprises vient d'etre annoncee — voici comment verifier si votre commerce est eligible.",
        language="fr", format="tip", topic="government small business subsidy",
        image_suggestion=None,
        needs_review=True,
        needs_review_reason="References a government subsidy program — could read as political or as an endorsement.",
        status="pending",
    ),
    dict(
        text="Is it true that switching mobile money providers during an election period is riskier? Separating fact from rumor.",
        language="en", format="myth_bust", topic="mobile money during elections",
        image_suggestion=None,
        needs_review=True,
        needs_review_reason="Mentions elections directly — high risk of reading as political commentary even framed as myth-busting.",
        status="pending",
    ),
    dict(
        text="[TRENDING] Central bank raises interest rates — what it means for your savings account this month.",
        language="en", format="tip", topic="central bank rate change",
        image_suggestion=None,
        needs_review=False, needs_review_reason=None, status="pending", source="trending",
    ),
    dict(
        text="5 depenses inutiles qui grignotent votre budget mensuel sans que vous le remarquiez.",
        language="fr", format="tip", topic="hidden monthly expenses",
        image_suggestion=None,
        needs_review=False, needs_review_reason=None, status="posted",
    ),
    dict(
        text="Why paper savings clubs (njangi) still beat some digital savings apps for discipline.",
        language="en", format="mini_story", topic="njangi vs digital savings",
        image_suggestion=None,
        needs_review=False, needs_review_reason=None, status="rejected",
    ),
]


def main():
    db.init_db()
    db.upsert_source_posts(SOURCE_POSTS)

    for draft in DRAFTS:
        status = draft.pop("status")
        source = draft.pop("source", "page_style")
        draft_id = db.insert_draft(
            text=draft["text"],
            language=draft["language"],
            format=draft["format"],
            topic=draft["topic"],
            image_suggestion=draft["image_suggestion"],
            needs_review=draft["needs_review"],
            needs_review_reason=draft["needs_review_reason"],
            source=source,
            batch_id="demo-seed",
        )
        if status == "posted":
            db.update_draft_status(draft_id, "posted", fb_post_id="demo_fb_post_123", posted_at="2026-08-10T10:00:00+0000")
        elif status == "rejected":
            db.update_draft_status(draft_id, "rejected")

    print(f"Seeded {len(SOURCE_POSTS)} source posts and {len(DRAFTS)} drafts.")


if __name__ == "__main__":
    main()
