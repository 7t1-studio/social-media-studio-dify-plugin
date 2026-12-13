from typing import Any

from dify_plugin import ToolProvider
from dify_plugin.errors.tool import ToolProviderCredentialValidationError

from sms_api import SocialMediaStudioClient, SocialMediaStudioError


class SocialMediaStudioProvider(ToolProvider):
    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        """Checks the key with GET /v1/accounts."""
        try:
            SocialMediaStudioClient(credentials.get("api_key", "")).list_accounts(limit=1)
        except SocialMediaStudioError as exc:
            raise ToolProviderCredentialValidationError(str(exc)) from None
