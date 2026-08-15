from datetime import datetime, timezone

from flask import Flask, flash, redirect, render_template, request, url_for

import claude_client
import db
import fb_client

app = Flask(__name__)
app.secret_key = "dev-only-secret-key-not-for-production"


@app.route("/")
def review_queue():
    drafts = db.get_drafts(status="pending")
    return render_template("review.html", drafts=drafts)


@app.route("/source-posts")
def source_posts():
    posts = db.get_source_posts()
    return render_template("source_posts.html", posts=posts)


@app.route("/drafts/<int:draft_id>/approve", methods=["POST"])
def approve_draft(draft_id):
    draft = db.get_draft(draft_id)
    if draft is None:
        flash("Draft not found.")
        return redirect(url_for("review_queue"))

    try:
        fb_post_id = fb_client.publish_text_post(draft["text"])
    except fb_client.MissingCredentialError as e:
        flash(f"Cannot publish: {e}")
        return redirect(url_for("review_queue"))
    except fb_client.FacebookAPIError as e:
        flash(f"Publish failed: {e}")
        return redirect(url_for("review_queue"))

    posted_at = datetime.now(timezone.utc).isoformat()
    db.update_draft_status(draft_id, "posted", fb_post_id=fb_post_id, posted_at=posted_at)
    flash(f"Posted to Page (id {fb_post_id}).")
    return redirect(url_for("review_queue"))


@app.route("/drafts/<int:draft_id>/edit", methods=["POST"])
def edit_draft(draft_id):
    new_text = request.form.get("text", "").strip()
    if not new_text:
        flash("Draft text cannot be empty.")
        return redirect(url_for("review_queue"))
    db.update_draft_text(draft_id, new_text)
    flash("Draft updated.")
    return redirect(url_for("review_queue"))


@app.route("/drafts/<int:draft_id>/regenerate", methods=["POST"])
def regenerate_draft(draft_id):
    draft = db.get_draft(draft_id)
    if draft is None:
        flash("Draft not found.")
        return redirect(url_for("review_queue"))

    slot = {"language": draft["language"], "format": draft["format"]}

    try:
        recent_posts = db.get_source_posts()
        new_draft = claude_client.regenerate_one(recent_posts, slot)
    except claude_client.MissingCredentialError as e:
        flash(f"Cannot regenerate: {e}")
        return redirect(url_for("review_queue"))
    except claude_client.GenerationError as e:
        flash(f"Regeneration failed: {e}")
        return redirect(url_for("review_queue"))

    db.update_draft_content(
        draft_id,
        text=new_draft["text"],
        topic=new_draft.get("topic"),
        image_suggestion=new_draft.get("image_suggestion"),
        needs_review=new_draft.get("needs_review", False),
        needs_review_reason=new_draft.get("needs_review_reason"),
    )
    flash("Draft regenerated.")
    return redirect(url_for("review_queue"))


@app.route("/drafts/<int:draft_id>/reject", methods=["POST"])
def reject_draft(draft_id):
    db.update_draft_status(draft_id, "rejected")
    flash("Draft rejected.")
    return redirect(url_for("review_queue"))


if __name__ == "__main__":
    db.init_db()
    app.run(debug=True, port=5000)
