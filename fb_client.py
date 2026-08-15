import requests

import config


class MissingCredentialError(Exception):
    pass


class FacebookAPIError(Exception):
    pass


def _require_credentials():
    if not config.FB_PAGE_ID or not config.FB_PAGE_ACCESS_TOKEN:
        raise MissingCredentialError(
            "FB_PAGE_ID / FB_PAGE_ACCESS_TOKEN are not set — see .env.example"
        )


def fetch_recent_posts(limit=20):
    """Fetch recent Page posts with engagement counts for style analysis."""
    _require_credentials()

    url = f"https://graph.facebook.com/{config.GRAPH_API_VERSION}/{config.FB_PAGE_ID}/posts"
    params = {
        "fields": (
            "id,message,created_time,permalink_url,"
            "likes.summary(true).limit(0),"
            "comments.summary(true).limit(0),"
            "shares"
        ),
        "limit": limit,
        "access_token": config.FB_PAGE_ACCESS_TOKEN,
    }

    try:
        resp = requests.get(url, params=params, timeout=15)
        resp.raise_for_status()
    except requests.HTTPError:
        _raise_facebook_error(resp)
    except requests.RequestException as e:
        raise FacebookAPIError(f"Network error contacting Facebook: {e}")

    data = resp.json().get("data", [])
    posts = []
    for post in data:
        posts.append(
            {
                "id": post["id"],
                "message": post.get("message", ""),
                "created_time": post.get("created_time", ""),
                "likes": post.get("likes", {}).get("summary", {}).get("total_count", 0),
                "comments": post.get("comments", {}).get("summary", {}).get("total_count", 0),
                "shares": post.get("shares", {}).get("count", 0),
            }
        )
    return posts


def publish_text_post(text):
    """Publish a text post to the Page. Returns the Facebook post id."""
    _require_credentials()

    url = f"https://graph.facebook.com/{config.GRAPH_API_VERSION}/{config.FB_PAGE_ID}/feed"
    data = {"message": text, "access_token": config.FB_PAGE_ACCESS_TOKEN}

    try:
        resp = requests.post(url, data=data, timeout=15)
        resp.raise_for_status()
    except requests.HTTPError:
        _raise_facebook_error(resp)
    except requests.RequestException as e:
        raise FacebookAPIError(f"Network error contacting Facebook: {e}")

    return resp.json()["id"]


def publish_photo_post(*args, **kwargs):
    raise NotImplementedError(
        "Image publishing is deferred — image_suggestion is text-only for human "
        "reference in this milestone, not generated image bytes."
    )


def _raise_facebook_error(resp):
    try:
        message = resp.json()["error"]["message"]
    except (ValueError, KeyError):
        message = resp.text
    raise FacebookAPIError(f"Facebook API error: {message}")
