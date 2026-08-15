# Facebook Community Manager

Learns your Facebook Page's voice, drafts new posts in that style with Claude, and
holds them in a review queue for human approval — nothing is ever published without
an explicit Approve.

This is **Milestone 1** of the full project brief: fetch + display recent Page posts,
generate a batch of drafts with format rotation / language alternation / content
guardrails baked in, and a minimal local review queue (approve/edit/regenerate/reject).

Deferred to later milestones: scheduling ("post at [time]"), the trending-news module,
and the performance feedback loop that shifts the language/format mix based on past
engagement. The database schema already tracks `language`, `format`, and `source` per
draft so those can be added later without a migration.

## Setup

```bash
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and fill in:

- `FB_PAGE_ID` and `FB_PAGE_ACCESS_TOKEN` — create a Facebook Developer App at
  developers.facebook.com and generate a Page Access Token with
  `pages_read_engagement`, `pages_manage_posts`, `pages_show_list` permissions.
- `ANTHROPIC_API_KEY` — from console.anthropic.com.

`.env` is gitignored — never commit real credentials.

## Try it without credentials

```bash
python seed_demo_drafts.py
python app.py
```

Open http://localhost:5000 to see the review queue with fixture drafts, and
http://localhost:5000/source-posts for the cached Page posts view. Approve/Regenerate
will show a clear error (no crash) since no real credentials are configured.

## Run it for real

```bash
python generate.py   # fetches real Page posts, generates real drafts via Claude
python app.py         # review queue at http://localhost:5000
```

Approving a draft publishes it to the Page immediately — there is no scheduling in
this milestone.

## Project layout

- `config.py` — env loading, niche/guardrail text, format & language lists
- `db.py` — SQLite schema and CRUD helpers
- `fb_client.py` — Graph API: fetch posts, publish a text post
- `claude_client.py` — slot planning + forced tool-use call to Claude
- `generate.py` — CLI that tops up the draft queue
- `app.py` — Flask review queue
- `seed_demo_drafts.py` — fixture data for browser-testing without API keys
