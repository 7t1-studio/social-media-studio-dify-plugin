# Social media studio

Publish and schedule social media posts from Dify agents and workflows with [Social media studio](https://so-me.studio): X, LinkedIn (profiles and Pages), Instagram, Facebook, TikTok, YouTube, Threads, Pinterest, Bluesky, Mastodon, Google Business Profile, WordPress, Dev.to, Dribbble, Discord and Slack.

**Author:** so-me-studio · **Version:** 0.1.0 · **Type:** tool · **Source:** https://github.com/7t1-studio/social-media-studio-dify-plugin · **Contact:** support@so-me.studio

## Tools

| Tool | What it does |
| --- | --- |
| List connected accounts | The workspace's social accounts with the Account ID a post needs |
| Create post | Publishes now, or schedules with `scheduled_at` (ISO 8601 with a time zone); optional media file IDs and first comment |
| Upload media | Uploads an image or video to the media library and returns its file ID for Create post |
| List posts | Posts with status, scheduled time, link and failure reason; filter by status and platform |
| Get post | One post's status, link and failure reason |
| Reschedule post | Moves a post to a new time |
| Unschedule post | Takes a scheduled post off the schedule |

## Setup

1. Sign up at https://so-me.studio and connect your social accounts. API access needs a paid plan.
2. In Social media studio, open **Settings > API** and create an API key.
3. In Dify, install the plugin, open **Tools > Social media studio > Authorize** and paste the key. The key is checked with a call to the accounts list.

Connection requirements: the Dify instance must reach `https://api.so-me.studio` over HTTPS; Upload media also sends the file to the storage link the API returns, on `8ceee95d15684ff4afd5e8f0d84e4913.r2.cloudflarestorage.com` (Social media studio's Cloudflare R2 storage). Both hosts are declared in `manifest.yaml` (`network.domains`).

## Usage

- In an agent, add the tools and ask, for example, "Schedule a LinkedIn post for Monday 9:00 Dhaka time announcing our webinar". The agent calls List connected accounts, then Create post.
- In a workflow, use Create post after an LLM node that writes the text; map the platform and, for scheduling, a time with a zone such as `2026-12-21T09:00:00+06:00`.
- Text must fit the platform limit (X 280, Bluesky 300, Threads and Mastodon 500 characters). Instagram, TikTok, YouTube and Pinterest need media: run Upload media first and pass the file IDs.
- Errors from the API (for example an expired account connection) come back as a text message that names the problem.

## Privacy

See [PRIVACY.md](PRIVACY.md).

## Development

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt pytest pyyaml
python -m pytest -q
dify plugin package .   # makes social_media_studio-0.1.0.difypkg (Dify plugin CLI)
```

Submitting to the Dify Marketplace: put the `.difypkg` in `so-me-studio/social_media_studio/` of a fork of
[langgenius/dify-plugins](https://github.com/langgenius/dify-plugins) and open a PR with its template
(risk level: Medium, since Create post writes to a third-party service and Upload media sends a file).
