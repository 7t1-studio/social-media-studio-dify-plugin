"""Small client for the Social media studio REST API (https://api.so-me.studio/v1)."""

from __future__ import annotations

import json
from typing import Any

import requests

BASE_URL = "https://api.so-me.studio"
TIMEOUT = (10, 60)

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

