"""Calls the Social media studio MCP server's posting catalog, the same 79 tools that
Claude and ChatGPT get (https://api.so-me.studio/mcp/posting).

The tool definitions are a snapshot in catalog.json (scripts/generate_tools.py writes
the Dify tool files from it). Dify parameters are flat, so an array or object
argument arrives as JSON text and is turned back into its value here.
"""

from __future__ import annotations

import json
import pathlib
from typing import Any

import requests

from .client import SocialMediaStudioError, clean, error_message

MCP_URL = "https://api.so-me.studio/mcp/posting"
USER_AGENT = "dify-plugin-social-media-studio/0.2.0"
TIMEOUT = (10, 300)

CATALOG_PATH = pathlib.Path(__file__).resolve().parent / "catalog.json"
_CATALOG: dict[str, dict] | None = None


def catalog() -> dict[str, dict]:
    global _CATALOG
    if _CATALOG is None:
        data = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
        _CATALOG = {tool["name"]: tool for tool in data["tools"]}
    return _CATALOG


def _types(schema: dict) -> list[str]:
    value = schema.get("type")
    if isinstance(value, list):
        return [t for t in value if t != "null"]
    return [value] if value else []


def is_json_param(schema: dict) -> bool:
    """Arrays, objects and unions travel as JSON text in Dify."""
    types = _types(schema)
    return len(types) != 1 or types[0] in ("array", "object")


def convert_argument(name: str, value: Any, schema: dict) -> Any:
    """One Dify parameter value as the MCP tool expects it."""
    types = _types(schema)
    if is_json_param(schema):
        if not isinstance(value, str):
            return value
        text = value.strip()
        try:
            return json.loads(text)
        except ValueError:
            items = schema.get("items") or {}
            # A plain list of strings may also be written "a, b".
            if types == ["array"] and _types(items) == ["string"]:
                return [part for part in text.replace(",", " ").split() if part]
            if "string" in types:
                return text
            raise SocialMediaStudioError(f"'{name}' must be JSON ({'/'.join(types) or 'value'}).") from None
    kind = types[0]
    if kind == "integer":
        try:
            number = float(value)
        except (TypeError, ValueError):
            raise SocialMediaStudioError(f"'{name}' must be a whole number.") from None
        if not number.is_integer():
            raise SocialMediaStudioError(f"'{name}' must be a whole number.")
        return int(number)
    if kind == "number":
        try:
            return float(value)
        except (TypeError, ValueError):
            raise SocialMediaStudioError(f"'{name}' must be a number.") from None
    if kind == "boolean":
        if isinstance(value, str):
            return value.strip().lower() in ("true", "1", "yes")
        return bool(value)
    return value.strip() if isinstance(value, str) else value


def build_arguments(tool_name: str, params: dict[str, Any]) -> dict[str, Any]:
    """MCP arguments from Dify parameters; empty values are left out."""
    tool = catalog()[tool_name]
    properties = (tool.get("inputSchema") or {}).get("properties") or {}
    arguments: dict[str, Any] = {}
    for name, schema in properties.items():
        value = params.get(name)
        if value is None or (isinstance(value, str) and not value.strip()):
            continue
        arguments[name] = convert_argument(name, value, schema)
    missing = [
        name
        for name in (tool.get("inputSchema") or {}).get("required") or []
        if name not in arguments
    ]
    if missing:
        raise SocialMediaStudioError(f"Missing required parameter(s): {', '.join(missing)}.")
    return arguments


def _rpc_message(response: requests.Response) -> dict:
    """The JSON-RPC answer, sent as JSON or as one server-sent event."""
    content_type = (response.headers.get("Content-Type") or "").lower()
    if "text/event-stream" in content_type:
        last = None
        for line in response.text.splitlines():
            if line.startswith("data:"):
                try:
                    last = json.loads(line[5:].strip())
                except ValueError:
                    continue
                if isinstance(last, dict) and ("result" in last or "error" in last):
                    return last
        if last is None:
            raise SocialMediaStudioError("The MCP server sent no answer.")
        return last
    try:
        return response.json()
    except ValueError:
        raise SocialMediaStudioError(f"Unexpected answer: {response.text.strip()[:300]}") from None


def call_tool(api_key: str, tool_name: str, arguments: dict[str, Any], session: requests.Session | None = None) -> Any:
    """Runs one tool and returns its result (structured content, parsed JSON or text)."""
    if not clean(api_key):
        raise SocialMediaStudioError("Missing Social media studio API key.")
    http = session or requests.Session()
    response = http.post(
        MCP_URL,
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool_name, "arguments": arguments}},
        headers={
            "X-API-Key": clean(api_key),
            "Accept": "application/json, text/event-stream",
            "Content-Type": "application/json",
            "User-Agent": USER_AGENT,
        },
        timeout=TIMEOUT,
    )
    if response.status_code >= 400:
        raise SocialMediaStudioError(error_message(response.status_code, response.text), response.status_code)
    message = _rpc_message(response)
    if message.get("error"):
        error = message["error"]
        raise SocialMediaStudioError(str(error.get("message") or error))
    result = message.get("result") or {}
    texts = [item.get("text", "") for item in result.get("content") or [] if item.get("type") == "text"]
    text = "\n".join(t for t in texts if t).strip()
    if result.get("isError"):
        raise SocialMediaStudioError(text or "The tool reported an error.")
    if result.get("structuredContent") is not None:
        return result["structuredContent"]
    try:
        return json.loads(text)
    except ValueError:
        return text
