# Social media studio

Run [Social media studio](https://so-me.studio) from Dify agents and workflows: posts, drafts, media, approvals, analytics, the inbox and comments, Auto-share and Platform Sync, on X, LinkedIn (profiles and Pages), Instagram, Facebook, TikTok, YouTube, Threads, Pinterest, Bluesky, Mastodon, Google Business Profile, WordPress, Dev.to, Dribbble, Discord and Slack.

**Author:** so-me-studio · **Version:** 0.2.0 · **Type:** tool · **Source:** https://github.com/7t1-studio/social-media-studio-dify-plugin · **Contact:** support@so-me.studio

## Tools

The plugin has the same 79 tools that Claude and ChatGPT get from Social media studio's MCP server
(`https://api.so-me.studio/mcp/posting`), plus **Upload media** for files attached in Dify: 80 in all.

| Area | Tools |
| --- | --- |
| Accounts and platform options | list_accounts, get_account, list_pinterest_boards, list_gmb_locations, list_discord_channels, list_slack_channels, get_tiktok_creator_info |
| Posts | list_posts, get_post, create_post, update_post, schedule_post, unschedule_post, delete_post, retry_post, get_calendar_posts |
| Drafts | list_drafts, get_draft, create_draft, update_draft, delete_draft, convert_draft |
| Media | upload_media, list_media, search_media, get_media_file, list_media_folders, presign_media_upload, request_media_upload, get_media_upload, validate_post_media, get_media_rules |
| Approvals and team notes | list_approvals, approve_post, reject_post, update_review_comment, resubmit_post, list_post_comments, add_post_comment, update_post_comment, delete_post_comment, mark_comments_as_read, list_team_members |
| Platform Sync | get_platform_sync_overview, get_platform_sync_history, create/update/pause/resume/delete_platform_sync_rule, retry_platform_sync_delivery, cancel_platform_sync_delivery |
| Auto-share | list_auto_share_sources, get_auto_share_source_options, list_auto_share_rules, get_auto_share_rule_items, create/update/delete_auto_share_rule, set_auto_share_rule_enabled, run_auto_share_rule_now |
| Analytics | get_analytics_overview, get_top_posts, get_account_analytics, get_account_content_analytics, get_post_analytics |
| Inbox and comments | get_inbox_overview, list_conversations, get_messages, search_inbox_messages, list_saved_replies, reply_to_conversation, send_private_reply, react_to_message, hide_inbox_message, edit_inbox_message, delete_inbox_message, update_conversation, assign_conversation, update_conversations_bulk |

Parameters keep the MCP names (`text`, `socialMedia`, `fileIds`, `scheduledAt`...). A list or object
parameter takes JSON, for example `fileIds` = `["f1","f2"]` (a list of IDs may also be written `f1, f2`).
What a tool may do follows the API key's workspace and role, like in Claude and ChatGPT.

Upgrading from 0.1.0: the tools now use these parameter names (`post_id` became `id`, `platform`
became `socialMedia`, `media_file_ids` became `fileIds`), so workflows that set the old fields need
those fields set again.

## Setup

1. Sign up at https://so-me.studio and connect your social accounts. API access needs a paid plan.
2. In Social media studio, open **Settings > API** and create an API key.
3. In Dify, install the plugin, open **Tools > Social media studio > Authorize** and paste the key. The key is checked with a call to the accounts list.

Connection requirements: the Dify instance must reach `https://api.so-me.studio` over HTTPS; Upload media also sends the file to the storage link the API returns, on `8ceee95d15684ff4afd5e8f0d84e4913.r2.cloudflarestorage.com` (Social media studio's Cloudflare R2 storage). Both hosts are declared in `manifest.yaml` (`network.domains`).

## Usage

- In an agent, add the tools and ask, for example, "Schedule a LinkedIn post for Monday 9:00 Dhaka time announcing our webinar". The agent calls list_accounts, then create_post.
- In a workflow, use create_post after an LLM node that writes the text; map `socialMedia` and, for scheduling, `scheduledAt` with a zone such as `2026-12-21T09:00:00+06:00`.
- Other examples: "Which of last week's posts did best on Instagram?" (get_top_posts), "Reply to the unread comments on yesterday's post" (list_conversations, reply_to_conversation), "Approve the posts waiting for review" (list_approvals, approve_post).
- Text must fit the platform limit (X 280, Bluesky 300, Threads and Mastodon 500 characters). Instagram, TikTok, YouTube and Pinterest need media: run upload_media first and pass the file IDs in `fileIds`.
- Errors from the API (for example an expired account connection) come back as a text message that names the problem.

## Privacy

See [PRIVACY.md](PRIVACY.md).

## Development

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt pytest pyyaml
python -m pytest -q
python scripts/generate_tools.py   # after refreshing sms_api/catalog.json (scripts/README.md)
dify plugin package .   # makes social_media_studio-0.2.0.difypkg (Dify plugin CLI)
```

Submitting to the Dify Marketplace: put the `.difypkg` in `so-me-studio/social_media_studio/` of a fork of
[langgenius/dify-plugins](https://github.com/langgenius/dify-plugins) and open a PR with its template
(risk level: Medium, since the tools write to a third-party service and Upload media sends a file).
