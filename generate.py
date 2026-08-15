import sys
import uuid

import claude_client
import config
import db
import fb_client


def main():
    db.init_db()

    pending = db.count_pending()
    if pending >= config.TARGET_PENDING_QUEUE_DEPTH:
        print(f"Queue already has {pending} pending drafts (target {config.TARGET_PENDING_QUEUE_DEPTH}) — nothing to do.")
        return

    n = config.TARGET_PENDING_QUEUE_DEPTH - pending
    print(f"Pending: {pending}. Generating {n} more drafts...")

    try:
        recent_posts = fb_client.fetch_recent_posts(limit=20)
        db.upsert_source_posts(recent_posts)
    except fb_client.MissingCredentialError as e:
        print(f"Skipping Facebook fetch (no credentials): {e}", file=sys.stderr)
        recent_posts = db.get_source_posts()
    except fb_client.FacebookAPIError as e:
        print(f"Facebook API error: {e}", file=sys.stderr)
        sys.exit(1)

    slots = claude_client.plan_batch_slots(n)

    try:
        drafts = claude_client.generate_drafts(recent_posts, slots)
    except claude_client.MissingCredentialError as e:
        print(f"Cannot generate drafts: {e}", file=sys.stderr)
        sys.exit(1)
    except claude_client.GenerationError as e:
        print(f"Draft generation failed: {e}", file=sys.stderr)
        sys.exit(1)

    batch_id = str(uuid.uuid4())
    for draft in drafts:
        db.insert_draft(
            text=draft["text"],
            language=draft["language"],
            format=draft["format"],
            topic=draft.get("topic"),
            image_suggestion=draft.get("image_suggestion"),
            needs_review=draft.get("needs_review", False),
            needs_review_reason=draft.get("needs_review_reason"),
            batch_id=batch_id,
        )

    print(f"Inserted {len(drafts)} new drafts (batch {batch_id}).")


if __name__ == "__main__":
    main()
