# Privacy

This plugin connects Dify to Social media studio (https://so-me.studio), operated by Seventy One Studio.

**What it sends.** When a tool runs, the plugin sends to the Social media studio API (`https://api.so-me.studio`) only what that tool needs: the post text, platform, account ID, schedule time, first comment and media file IDs (Create post, Reschedule post), a post ID (Get post, Unschedule post), filters (List posts, List connected accounts), or the file you attach (Upload media, which is stored in your Social media studio media library through a signed upload link). Posts you create are published to the social networks you choose.

**Credentials.** Your API key is stored by Dify as a secret credential and sent only in the `X-API-Key` header to `https://api.so-me.studio`. The plugin does not log it.

**What the plugin keeps.** Nothing. It has no storage of its own and sends no data to any other party.

**What Social media studio keeps.** Posts, media and account data are kept in your Social media studio workspace as described in its privacy policy: https://so-me.studio/privacy-policy

Contact: support@so-me.studio
