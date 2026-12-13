"""Unit tests: request building, error text, HTTP calls (with a fake session) and the YAML files."""

import json
import pathlib
from types import SimpleNamespace

import pytest
import yaml

from sms_api import SocialMediaStudioClient, SocialMediaStudioError, build_post_body, post_summary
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


def test_text_post_publishes_now():
    assert build_post_body({"platform": "linkedin", "text": " Hello "}) == {
        "text": "Hello",
        "socialMedia": "LINKEDIN",
        "postType": "TEXT",
    }


def test_media_and_schedule():
    body = build_post_body(
        {
            "platform": "INSTAGRAM",
            "text": "Photo",
            "media_file_ids": "a, b",
            "scheduled_at": "2030-01-01T09:00:00+06:00",
            "account_id": "1784",
            "first_comment": "#tag",
        }
    )
    assert body["postType"] == "CAROUSEL"
    assert body["fileIds"] == ["a", "b"]
    assert body["scheduledAt"] == "2030-01-01T09:00:00+06:00"
    assert body["accountId"] == "1784"
    assert body["firstComment"] == "#tag"


def test_several_images_without_carousel():
    body = build_post_body({"platform": "FACEBOOK", "text": "x", "media_file_ids": "a b"})
    assert body["postType"] == "MULTIPLE_IMAGES"


@pytest.mark.parametrize(
    "params, message",
    [
        ({"platform": "MYSPACE", "text": "x"}, "Unknown platform"),
        ({"platform": "TWITTER", "text": ""}, "Text is required"),
        ({"platform": "TWITTER", "text": "x", "post_type": "VIDEO"}, "needs media file IDs"),
        ({"platform": "TWITTER", "text": "x", "post_type": "GIF"}, "Unknown post type"),
    ],
)
def test_refuses_bad_input(params, message):
    with pytest.raises(SocialMediaStudioError, match=message):
        build_post_body(params)


def test_error_messages_use_the_api_words():
    assert "text too long; bad" in error_message(400, json.dumps({"message": ["text too long", "bad"]}))
    assert "Reconnect" in error_message(500, json.dumps({"message": "x", "customerMessage": "Reconnect LinkedIn"}))
    assert "refused" in error_message(401, "{}")
    assert "Rate limit" in error_message(429, "")
    assert error_message(502, "Bad gateway") == "HTTP 502: Bad gateway"


def test_create_post_sends_the_key_and_body():
    session = FakeSession([FakeResponse(201, {"id": "p1", "postStatus": "SCHEDULED", "socialMedia": "TWITTER"})])
    client = SocialMediaStudioClient("sk_live_x", session=session)
    post = client.create_post({"text": "hi", "socialMedia": "TWITTER", "postType": "TEXT"})
    method, url, kwargs = session.calls[0]
    assert (method, url) == ("POST", "https://api.so-me.studio/v1/posts")
    assert kwargs["headers"]["X-API-Key"] == "sk_live_x"
    assert kwargs["json"]["text"] == "hi"
    assert kwargs["timeout"]
    assert post_summary(post)["status"] == "SCHEDULED"


def test_api_error_raises_readable_error():
    session = FakeSession([FakeResponse(400, {"message": "Text exceeds 280 characters"})])
    client = SocialMediaStudioClient("k", session=session)
    with pytest.raises(SocialMediaStudioError, match="280"):
        client.create_post({})


def test_list_accounts_filters_by_platform():
    data = [
        {"platform": "TWITTER", "accountId": "1", "accountName": "A", "userName": "a"},
        {"platform": "LINKEDIN", "accountId": "2", "accountName": "B", "userName": "b"},
    ]
    client = SocialMediaStudioClient("k", session=FakeSession([FakeResponse(200, {"data": data})]))
    assert client.list_accounts(platform="LINKEDIN") == [
        {"platform": "LINKEDIN", "accountId": "2", "name": "B", "userName": "b"}
    ]


def test_post_ids_are_escaped():
    session = FakeSession([FakeResponse(200, {"id": "x"})])
    SocialMediaStudioClient("k", session=session).get_post("../admin")
    assert session.calls[0][1] == "https://api.so-me.studio/v1/posts/..%2Fadmin"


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
    list(tool._invoke({"post_id": "p1"}))
    assert messages == ["Social media studio: Missing Social media studio API key."]
