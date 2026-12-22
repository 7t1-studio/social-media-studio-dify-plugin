"""Base class of the generated tools: each one names its MCP tool in TOOL_NAME."""

from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from .client import SocialMediaStudioError
from .mcp import build_arguments, call_tool


class McpTool(Tool):
    TOOL_NAME = ""

    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage]:
        try:
            arguments = build_arguments(self.TOOL_NAME, tool_parameters)
            result = call_tool(self.runtime.credentials.get("api_key", ""), self.TOOL_NAME, arguments)
            if isinstance(result, (dict, list)):
                yield self.create_json_message(result if isinstance(result, dict) else {"items": result})
            else:
                yield self.create_text_message(str(result))
        except SocialMediaStudioError as exc:
            yield self.create_text_message(f"Social media studio: {exc}")
