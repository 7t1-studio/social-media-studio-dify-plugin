from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from sms_api import SocialMediaStudioClient, SocialMediaStudioError, clean, post_summary


class UnschedulePostTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage]:
        try:
            client = SocialMediaStudioClient(self.runtime.credentials.get("api_key", ""))
            yield self.create_json_message(post_summary(client.unschedule_post(clean(tool_parameters.get("post_id")))))
        except SocialMediaStudioError as exc:
            yield self.create_text_message(f"Social media studio: {exc}")
