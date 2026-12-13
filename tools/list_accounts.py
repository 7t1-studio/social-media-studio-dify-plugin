from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from sms_api import SocialMediaStudioClient, SocialMediaStudioError, clean


class ListAccountsTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage]:
        try:
            client = SocialMediaStudioClient(self.runtime.credentials.get("api_key", ""))
            accounts = client.list_accounts(platform=clean(tool_parameters.get("platform")).upper())
            yield self.create_json_message({"accounts": accounts, "count": len(accounts)})
        except SocialMediaStudioError as exc:
            yield self.create_text_message(f"Social media studio: {exc}")
