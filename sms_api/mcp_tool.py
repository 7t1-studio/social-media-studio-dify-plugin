"""What every generated tool runs. A function, not a base class: Dify loads each tool file
by looking for exactly one subclass of Tool in it, and an imported base class is a second one."""

from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from .client import SocialMediaStudioError
from .mcp import build_arguments, call_tool


def invoke_mcp_tool(tool: Tool, tool_name: str, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage]:
    try:
        arguments = build_arguments(tool_name, tool_parameters)
        result = call_tool(tool.runtime.credentials.get("api_key", ""), tool_name, arguments)
        if isinstance(result, (dict, list)):
            yield tool.create_json_message(result if isinstance(result, dict) else {"items": result})
        else:
            yield tool.create_text_message(str(result))
    except SocialMediaStudioError as exc:
        yield tool.create_text_message(f"Social media studio: {exc}")
