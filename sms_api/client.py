"""Small client for the Social media studio REST API (https://api.so-me.studio/v1)."""

from __future__ import annotations

import json
from typing import Any

import requests

BASE_URL = "https://api.so-me.studio"
TIMEOUT = (10, 60)

PLATFORMS = [
    "TWITTER",
    "LINKEDIN",
    "LINKEDIN_PAGE",
    "FACEBOOK",
    "INSTAGRAM",
    "TIKTOK",
    "YOUTUBE",
    "THREADS",
    "PINTEREST",
    "BLUESKY",
    "MASTODON",
    "GOOGLE_MY_BUSINESS",
    "WORDPRESS",
    "DEV_TO",
    "DRIBBBLE",
    "DISCORD",
    "SLACK",
]
POST_TYPES = ["TEXT", "IMAGE", "MULTIPLE_IMAGES", "VIDEO", "CAROUSEL", "REEL", "STORY"]
# Platforms whose own name for a post of several images is CAROUSEL.
CAROUSEL_FIRST = ("INSTAGRAM", "THREADS", "LINKEDIN", "LINKEDIN_PAGE")
POST_STATUSES = ["SCHEDULED", "POSTED", "FAILED", "PENDING", "PENDING_APPROVAL", "REJECTED", "DRAFT"]
# Types the API refuses to presign (it would serve them as pages).
REFUSED_UPLOAD_TYPES = ("text/html", "image/svg+xml", "application/xml", "text/xml")


class SocialMediaStudioError(Exception):
    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


def error_message(status_code: int, body: str) -> str:
    """The API's own words: customerMessage, fallbackMessage or message (a string or a list)."""
    text = ""
    try:
        parsed = json.loads(body)
        raw = parsed.get("customerMessage") or parsed.get("fallbackMessage") or parsed.get("message")
        if isinstance(raw, list):
            text = "; ".join(str(item) for item in raw)
        elif raw:
            text = str(raw)
    except (ValueError, AttributeError):
        text = ""
    if not text:
        text = (body or "").strip()[:300]
    if status_code == 401:
        return f"The Social media studio API key was refused. {text}".strip()
    if status_code == 429:
        return f"Rate limit reached; try again in a minute. {text}".strip()
    return f"HTTP {status_code}: {text}"


def clean(value: Any) -> str:
    return str(value).strip() if value is not None else ""


def split_ids(value: Any) -> list[str]:
    return [part for part in clean(value).replace(",", " ").split() if part]


class SocialMediaStudioClient:
    def __init__(self, api_key: str, session: requests.Session | None = None):
        if not clean(api_key):
            raise SocialMediaStudioError("Missing Social media studio API key.")
        self._key = clean(api_key)
        self._session = session or requests.Session()

    def _request(self, method: str, path: str, *, params: dict | None = None, body: Any = None) -> Any:
        response = self._session.request(
            method,
            BASE_URL + path,
            params={k: v for k, v in (params or {}).items() if v not in (None, "")},
            json=body,
            headers={"X-API-Key": self._key, "Accept": "application/json"},
            timeout=TIMEOUT,
        )
        if response.status_code >= 400:
            raise SocialMediaStudioError(error_message(response.status_code, response.text), response.status_code)
        if not response.content:
            return {}
        return response.json()

    def list_accounts(self, platform: str = "", limit: int = 100) -> list[dict]:
        data = self._request("GET", "/v1/accounts", params={"limit": limit}).get("data", [])
        accounts = [
            {
                "platform": item.get("platform"),
                "accountId": item.get("accountId"),
                "name": item.get("accountName"),
                "userName": item.get("userName"),
            }
            for item in data
        ]
        if platform:
            accounts = [a for a in accounts if a["platform"] == platform]
        return accounts

    def create_post(self, body: dict) -> dict:
        return self._request("POST", "/v1/posts", body=body)

    def list_posts(self, status: str = "", platform: str = "", page: int = 1, limit: int = 20) -> dict:
        return self._request(
            "GET",
            "/v1/posts",
            params={"status": status, "socialMedia": platform, "page": page, "limit": limit},
        )

    def get_post(self, post_id: str) -> dict:
        return self._request("GET", f"/v1/posts/{requests.utils.quote(post_id, safe='')}")

    def schedule_post(self, post_id: str, scheduled_at: str) -> dict:
        return self._request(
            "POST", f"/v1/posts/{requests.utils.quote(post_id, safe='')}/schedule", body={"scheduledAt": scheduled_at}
        )

    def unschedule_post(self, post_id: str) -> dict:
        return self._request("POST", f"/v1/posts/{requests.utils.quote(post_id, safe='')}/unschedule")

    def upload_media(self, filename: str, mimetype: str, content: bytes) -> dict:
        """Reserve a media library file, then PUT the bytes to its presigned URL."""
        if not mimetype or mimetype.lower().startswith(REFUSED_UPLOAD_TYPES):
            raise SocialMediaStudioError("Only image and video files can be uploaded.")
        reserved = self._request(
            "POST",
            "/v1/media/presign-upload",
            body={"files": [{"filename": filename, "mimetype": mimetype, "size": len(content)}]},
        )
        item = reserved[0] if isinstance(reserved, list) and reserved else None
        if not item or not item.get("uploadUrl"):
            raise SocialMediaStudioError("The API did not return an upload URL.")
        # The URL is signed with this Content-Type; another value fails with 403.
        put = self._session.put(
            item["uploadUrl"], data=content, headers={"Content-Type": mimetype}, timeout=(10, 300)
        )
        if put.status_code >= 400:
            raise SocialMediaStudioError(f"Upload failed with HTTP {put.status_code}.", put.status_code)
        return {"fileId": item.get("fileId"), "url": item.get("fileSrc"), "filename": filename}


def build_post_body(params: dict) -> dict:
    """Request body for POST /v1/posts from tool parameters; raises on bad input."""
    platform = clean(params.get("platform")).upper()
    if platform not in PLATFORMS:
        raise SocialMediaStudioError(f"Unknown platform '{platform}'. Use one of: {', '.join(PLATFORMS)}.")
    text = clean(params.get("text"))
    if not text:
        raise SocialMediaStudioError("Text is required.")
    file_ids = split_ids(params.get("media_file_ids"))
    post_type = clean(params.get("post_type")).upper()
    if not post_type:
        if not file_ids:
            post_type = "TEXT"
        elif len(file_ids) == 1:
            post_type = "IMAGE"
        else:
            post_type = "CAROUSEL" if platform in CAROUSEL_FIRST else "MULTIPLE_IMAGES"
    if post_type not in POST_TYPES:
        raise SocialMediaStudioError(f"Unknown post type '{post_type}'. Use one of: {', '.join(POST_TYPES)}.")
    if post_type != "TEXT" and not file_ids:
        raise SocialMediaStudioError(f"{post_type} needs media file IDs (use Upload media first).")
    body: dict[str, Any] = {"text": text, "socialMedia": platform, "postType": post_type}
    if clean(params.get("account_id")):
        body["accountId"] = clean(params.get("account_id"))
    if clean(params.get("scheduled_at")):
        body["scheduledAt"] = clean(params.get("scheduled_at"))
    if file_ids:
        body["fileIds"] = file_ids
    if clean(params.get("first_comment")):
        body["firstComment"] = clean(params.get("first_comment"))
    return body


def post_summary(post: dict) -> dict:
    summary = {
        "id": post.get("id"),
        "platform": post.get("socialMedia"),
        "status": post.get("postStatus"),
        "scheduledAt": post.get("scheduledAt"),
        "link": post.get("shareUrl"),
        "text": post.get("text"),
    }
    failure = post.get("failureMessage") or post.get("failureReason")
    if failure:
        summary["failure"] = failure
    warnings = [w.get("message") or w.get("code") for w in post.get("warnings") or [] if isinstance(w, dict)]
    if warnings:
        summary["warnings"] = warnings
    return summary
