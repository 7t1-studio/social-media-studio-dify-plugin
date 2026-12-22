# Privacy

This plugin connects Dify to Social media studio (https://so-me.studio), operated by Seventy One Studio.

**What it sends.** When a tool runs, the plugin sends to Social media studio (`https://api.so-me.studio`, the MCP endpoint `/mcp/posting` and, for the key check and Upload media, the REST API) only that tool's parameters: for example post text, platforms, account IDs, schedule times and media file IDs, a post or conversation ID, a reply text, or filters. Upload media sends the file you attach, which is stored in your Social media studio media library through a signed upload link. Posts and replies you create are published to the social networks you choose.

**Credentials.** Your API key is stored by Dify as a secret credential and sent only in the `X-API-Key` header to `https://api.so-me.studio`. The plugin does not log it.

**What the plugin keeps.** Nothing. It has no storage of its own and sends no data to any other party.

**What Social media studio keeps.** Posts, media and account data are kept in your Social media studio workspace as described in its privacy policy: https://so-me.studio/privacy-policy

Contact: support@so-me.studio
