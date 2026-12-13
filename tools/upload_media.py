from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from sms_api import SocialMediaStudioClient, SocialMediaStudioError


class UploadMediaTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage]:
        try:
            client = SocialMediaStudioClient(self.runtime.credentials.get("api_key", ""))
            file = tool_parameters.get("file")
            if file is None:
                raise SocialMediaStudioError("Attach an image or video file.")
            filename = file.filename or f"upload{file.extension or ''}"
            uploaded = client.upload_media(filename, file.mime_type or "", file.blob)
            yield self.create_json_message(uploaded)
        except SocialMediaStudioError as exc:
            yield self.create_text_message(f"Social media studio: {exc}")
