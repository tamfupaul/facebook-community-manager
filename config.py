import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

FB_PAGE_ID = os.environ.get("FB_PAGE_ID") or None
FB_PAGE_ACCESS_TOKEN = os.environ.get("FB_PAGE_ACCESS_TOKEN") or None
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY") or None

GRAPH_API_VERSION = "v21.0"
CLAUDE_MODEL = "claude-sonnet-5"

LANGUAGES = ["fr", "en"]
FORMATS = ["tip", "myth_bust", "question_poll", "mini_story", "seasonal_hook"]

TARGET_PENDING_QUEUE_DEPTH = 14  # ~1 week at 2 posts/day

DB_PATH = Path(__file__).parent / "data" / "drafts.db"

NICHE_TEXT = """This is the content strategy assistant for a Facebook Page focused on
Money & Financial Literacy for a Cameroon/CEMAC audience: mobile money (Orange Money,
MTN MoMo), saving habits, credit and loans, avoiding scams, and small business finance.

The page owner, Paul, has a microfinance and ICT background from working at RIC S.A.,
a microfinance institution — this gives the page real credibility on these topics, and
posts should reflect practical, on-the-ground knowledge rather than generic advice."""

GUARDRAILS_TEXT = """Content guardrails (hard rules):
- Stay strictly apolitical: no commentary on partisan politics, elections, government
  criticism or praise, or divisive social/cultural issues (this includes things like
  LGBTQ debates, religious disputes, abortion, ethnic/tribal tensions). This is a broad
  "avoid all divisive topics" rule, not a list targeting any one group.
- Avoid inflammatory, controversial, or engagement-bait framing generally. The goal is
  broad appeal, not manufactured controversy.
- Optimize for genuine growth and trust: content that is useful, entertaining,
  shareable, or that builds credibility with the page's actual audience — the kind of
  content that earns follows and makes an audience receptive to future products,
  sponsorships, or paid offers.
- When a topic is ambiguous and could plausibly be read as political, sensitive, or
  divisive — even if you judge it to actually be fine — set needs_review=true and give a
  one-sentence reason. Err toward flagging rather than silently drafting it as safe."""
