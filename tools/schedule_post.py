from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from sms_api import SocialMediaStudioClient, SocialMediaStudioError, clean, post_summary


class SchedulePostTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage]:
        try:
            client = SocialMediaStudioClient(self.runtime.credentials.get("api_key", ""))
            post = client.schedule_post(clean(tool_parameters.get("post_id")), clean(tool_parameters.get("scheduled_at")))
            yield self.create_json_message(post_summary(post))
        except SocialMediaStudioError as exc:
            yield self.create_text_message(f"Social media studio: {exc}")
