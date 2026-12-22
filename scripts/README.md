# Refreshing the tool catalog

`sms_api/catalog.json` is a snapshot of the assistant catalog of the Social media studio MCP
server: the tools `filterToolsForProfile(TOOL_DEFINITIONS, 'posting')` returns in
`apps/backend/src/api/mcp/constants/` of the main repository (the same list Claude and ChatGPT get).
Each entry keeps `name`, `title`, `description`, `inputSchema` and `readOnly`.

When the backend adds, removes or changes one of those tools:

1. Dump the list from the backend sources (for example by bundling the two constants files with
   esbuild and printing the filtered list as JSON) into `sms_api/catalog.json`, in the same shape.
2. `python scripts/generate_tools.py` rewrites `tools/<name>.yaml`, `tools/<name>.py` and the tool
   list of `provider/social_media_studio.yaml`, and removes files of tools that left.
3. `python -m pytest -q` (one test fails while a generated file is out of date), raise the version
   in `manifest.yaml` and `pyproject.toml`, package and submit.
