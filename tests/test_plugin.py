"""Unit tests: request building, error text, HTTP calls (with a fake session) and the YAML files."""

import json
import pathlib
from types import SimpleNamespace

import pytest
import yaml

from sms_api import SocialMediaStudioClient, SocialMediaStudioError, build_arguments, call_tool, catalog
from sms_api.client import error_message

ROOT = pathlib.Path(__file__).resolve().parent.parent


class FakeResponse:
    def __init__(self, status_code=200, payload=None, text=None):
        self.status_code = status_code
        self._payload = payload
        self.text = text if text is not None else json.dumps(payload if payload is not None else {})
        self.content = self.text.encode()

    def json(self):
        return json.loads(self.text)


class FakeSession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def request(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        return self.responses.pop(0)

    def put(self, url, **kwargs):
        self.calls.append(("PUT", url, kwargs))
        return self.responses.pop(0)


def test_error_messages_use_the_api_words():
    assert "text too long; bad" in error_message(400, json.dumps({"message": ["text too long", "bad"]}))
    assert "Reconnect" in error_message(500, json.dumps({"message": "x", "customerMessage": "Reconnect LinkedIn"}))
    assert "refused" in error_message(401, "{}")
    assert "Rate limit" in error_message(429, "")
    assert error_message(502, "Bad gateway") == "HTTP 502: Bad gateway"


def test_list_accounts_filters_by_platform():
    data = [
        {"platform": "TWITTER", "accountId": "1", "accountName": "A", "userName": "a"},
        {"platform": "LINKEDIN", "accountId": "2", "accountName": "B", "userName": "b"},
    ]
    client = SocialMediaStudioClient("k", session=FakeSession([FakeResponse(200, {"data": data})]))
    assert client.list_accounts(platform="LINKEDIN") == [
        {"platform": "LINKEDIN", "accountId": "2", "name": "B", "userName": "b"}
    ]


def test_upload_presigns_then_puts_with_the_signed_type():
    session = FakeSession(
        [
            FakeResponse(201, [{"fileId": "f1", "uploadUrl": "https://storage.example/put", "fileSrc": "https://cdn/x.png"}]),
            FakeResponse(200, text=""),
        ]
    )
    result = SocialMediaStudioClient("k", session=session).upload_media("x.png", "image/png", b"123")
    presign, put = session.calls
    assert presign[2]["json"] == {"files": [{"filename": "x.png", "mimetype": "image/png", "size": 3}]}
    assert put[0] == "PUT" and put[2]["headers"] == {"Content-Type": "image/png"}
    assert "X-API-Key" not in put[2]["headers"]
    assert result == {"fileId": "f1", "url": "https://cdn/x.png", "filename": "x.png"}


def test_upload_refuses_pages():
    with pytest.raises(SocialMediaStudioError, match="image and video"):
        SocialMediaStudioClient("k", session=FakeSession([])).upload_media("a.svg", "image/svg+xml", b"<svg/>")


def test_yaml_files_are_consistent():
    manifest = yaml.safe_load((ROOT / "manifest.yaml").read_text())
    provider = yaml.safe_load((ROOT / "provider" / "social_media_studio.yaml").read_text())
    assert manifest["author"] == provider["identity"]["author"] == "so-me-studio"
    assert manifest["tags"] == ["social"]
    assert (ROOT / "_assets" / manifest["icon"]).exists()
    assert (ROOT / manifest["privacy"]).exists()
    for tool_file in provider["tools"]:
        tool = yaml.safe_load((ROOT / tool_file).read_text())
        assert tool["identity"]["author"] == "so-me-studio"
        assert (ROOT / tool["extra"]["python"]["source"]).exists()
        for param in tool["parameters"]:
            assert param["form"] == "llm"
            assert param["llm_description"]
            if param["type"] == "select":
                assert param["options"]


def test_tool_reports_errors_as_text(monkeypatch):
    from tools.get_post import GetPostTool

    tool = GetPostTool.__new__(GetPostTool)
    tool.runtime = SimpleNamespace(credentials={"api_key": ""})
    messages = []
    tool.create_text_message = lambda text: messages.append(text) or text
    list(tool._invoke({"id": "p1"}))
    assert messages == ["Social media studio: Missing Social media studio API key."]


class FakeMcpResponse(FakeResponse):
    def __init__(self, status_code=200, payload=None, text=None, content_type="application/json"):
        super().__init__(status_code, payload, text)
        self.headers = {"Content-Type": content_type}


class FakeMcpSession:
    def __init__(self, response):
        self.response = response
        self.calls = []

    def post(self, url, **kwargs):
        self.calls.append((url, kwargs))
        return self.response


def rpc(result):
    return {"jsonrpc": "2.0", "id": 1, "result": result}


def test_catalog_is_the_79_assistant_tools():
    tools = catalog()
    assert len(tools) == 79
    for name in ("create_post", "list_conversations", "get_post_analytics", "approve_post", "create_auto_share_rule"):
        assert name in tools


def test_every_catalog_tool_has_its_dify_files():
    provider = yaml.safe_load((ROOT / "provider" / "social_media_studio.yaml").read_text())
    listed = {pathlib.Path(f).stem for f in provider["tools"]}
    assert listed == set(catalog()) | {"upload_media"}


def test_generated_files_are_up_to_date():
    import subprocess
    import sys

    result = subprocess.run([sys.executable, "scripts/generate_tools.py", "--check"], cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout


def test_arguments_are_converted_from_dify_values():
    args = build_arguments(
        "create_post",
        {
            "text": " Hello ",
            "socialMedia": "TWITTER",
            "fileIds": "a, b",
            "threadParts": '[{"text": "two"}]',
            "scheduledAt": "",
            "unknown": "ignored",
        },
    )
    assert args["text"] == "Hello"
    assert args["fileIds"] == ["a", "b"]
    assert args["threadParts"] == [{"text": "two"}]
    assert "scheduledAt" not in args and "unknown" not in args


def test_numbers_and_booleans():
    schema_int = {"type": "integer"}
    from sms_api.mcp import convert_argument

    assert convert_argument("limit", "20", schema_int) == 20
    assert convert_argument("on", "true", {"type": "boolean"}) is True
    with pytest.raises(SocialMediaStudioError, match="whole number"):
        convert_argument("limit", "2.5", schema_int)
    with pytest.raises(SocialMediaStudioError, match="must be JSON"):
        convert_argument("metaData", "{bad", {"type": "object"})


def test_missing_required_parameter():
    required = catalog()["get_post"]["inputSchema"]["required"]
    with pytest.raises(SocialMediaStudioError, match=required[0]):
        build_arguments("get_post", {})


def test_call_tool_sends_json_rpc_with_the_key():
    session = FakeMcpSession(FakeMcpResponse(200, rpc({"content": [{"type": "text", "text": '{"id": "p1"}'}]})))
    assert call_tool("sk_live_x", "get_post", {"id": "p1"}, session=session) == {"id": "p1"}
    url, kwargs = session.calls[0]
    assert url == "https://api.so-me.studio/mcp/posting"
    assert kwargs["headers"]["X-API-Key"] == "sk_live_x"
    assert "text/event-stream" in kwargs["headers"]["Accept"]
    assert kwargs["json"]["method"] == "tools/call"
    assert kwargs["json"]["params"] == {"name": "get_post", "arguments": {"id": "p1"}}


def test_call_tool_reads_server_sent_events_and_structured_content():
    body = "event: message\ndata: " + json.dumps(rpc({"content": [], "structuredContent": {"items": [1]}})) + "\n\n"
    session = FakeMcpSession(FakeMcpResponse(200, text=body, content_type="text/event-stream"))
    assert call_tool("k", "list_accounts", {}, session=session) == {"items": [1]}


def test_tool_errors_and_http_errors_are_readable():
    session = FakeMcpSession(FakeMcpResponse(200, rpc({"isError": True, "content": [{"type": "text", "text": "Reconnect X"}]})))
    with pytest.raises(SocialMediaStudioError, match="Reconnect X"):
        call_tool("k", "create_post", {}, session=session)
    session = FakeMcpSession(FakeMcpResponse(401, {"message": "Invalid API key"}))
    with pytest.raises(SocialMediaStudioError, match="refused"):
        call_tool("k", "list_accounts", {}, session=session)
    session = FakeMcpSession(FakeMcpResponse(200, {"jsonrpc": "2.0", "id": 1, "error": {"code": -32602, "message": "Unknown tool"}}))
    with pytest.raises(SocialMediaStudioError, match="Unknown tool"):
        call_tool("k", "nope", {}, session=session)


def test_dify_loads_exactly_one_tool_class_from_every_tool_file():
    """Dify refuses a tool file with two Tool subclasses in it (an imported base class counts)."""
    from dify_plugin import Tool
    from dify_plugin.core.utils.class_loader import load_single_subclass_from_source

    provider = yaml.safe_load((ROOT / "provider" / "social_media_studio.yaml").read_text())
    for tool_file in provider["tools"]:
        source = yaml.safe_load((ROOT / tool_file).read_text())["extra"]["python"]["source"]
        load_single_subclass_from_source(
            module_name=source.removesuffix(".py").replace("/", "."),
            script_path=str(ROOT / source),
            parent_type=Tool,
        )
