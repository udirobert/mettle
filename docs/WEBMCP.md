# WebMCP

The `/webmcp` page exposes Mettle's four conversation phases as browser-native
agent tools. The page registers six tools with `document.modelContext`:

- `mettle_get_event` — load stakes and counterpart profile
- `mettle_extract_context` — extract claims from pasted email/thread
- `mettle_run_coach` — multi-perspective Coach debate (Skeptic + Elena +
  Negotiator)
- `mettle_rehearse_opponent` — in-character skeptical response
- `mettle_ask_wingman` — quick tactical reply for a live moment
- `mettle_run_debrief` — commitments, open objections, and next actions

The tool `execute` handlers call `/api/webmcp/*`, which proxies to the same
LangGraph functions used by the CopilotKit UI. This lets the in-browser agent
prepare, rehearse, support, and debrief a conversation without leaving the tab.

To test locally with Chrome, enable `chrome://flags/#enable-webmcp-testing` and
open `http://localhost:3000/webmcp`. ChatGPT's in-app browser supports WebMCP
out of the box.
