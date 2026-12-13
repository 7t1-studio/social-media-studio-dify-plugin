from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from sms_api import SocialMediaStudioClient, SocialMediaStudioError, clean, post_summary


class ListPostsTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage]:
        try:
            client = SocialMediaStudioClient(self.runtime.credentials.get("api_key", ""))
            try:
                limit = max(1, min(100, int(tool_parameters.get("limit") or 20)))
            except (TypeError, ValueError):
                limit = 20
            result = client.list_posts(
                status=clean(tool_parameters.get("status")).upper(),
                platform=clean(tool_parameters.get("platform")).upper(),
                limit=limit,
            )
            posts = [post_summary(post) for post in result.get("data", [])]
            yield self.create_json_message({"posts": posts, "count": len(posts), "meta": result.get("meta")})
        except SocialMediaStudioError as exc:
            yield self.create_text_message(f"Social media studio: {exc}")
