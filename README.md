# Taskbridge

[![Offline verification](https://github.com/chrisbremmer/taskbridge/actions/workflows/tests.yml/badge.svg)](https://github.com/chrisbremmer/taskbridge/actions/workflows/tests.yml)

A hosted-first Google Tasks integration kit for personal AI assistants. Google Tasks remains the only task store. No task database, reverse tunnel, hosted proxy or model API key.

| Where you work | Start here | What runs |
|---|---|---|
| ChatGPT web, existing chats, Dot, mobile, cloud | [Hosted pilot](docs/hosted.md) | The assistant connects directly to Google if the host permits it. No local process. |
| Codex or Claude Code on macOS | [Local setup](docs/local.md) | Optional stdio adapter with a read-only default, verified account and supervised writer |
| Any host | [Assistant instructions](skills/google-tasks/SKILL.md) | Routing, dates, priority review and honest failure handling |
| Review or rollout | [Acceptance checklist](docs/acceptance.md) · [Security](SECURITY.md) | Test each surface separately before trusting it |

**Status** · The local MCP protocol and policy engine are tested with synthetic data. Public Google discovery is independently testable. Live OAuth, Google mutations, assistant entitlements, native confirmation UI and device sync require a user-authorized pilot. This repository does not automatically install a ChatGPT plugin.

## Try it without credentials

Use Python 3.11+ and [uv](https://docs.astral.sh/uv/). From the repository root:

```sh
uv sync --locked
uv run --locked pytest -q
uv run --locked python -m taskbridge probe
```

The tests start a real local MCP client and server with an in-memory fixture. The probe checks only public Google discovery metadata. For an interactive demo, point a stdio client at the command below and ask which library book is overdue. A stdio server waits for MCP messages when started on its own.

```sh
uv run --locked python -m taskbridge demo
```

## What ships

- **list_task_lists** resolves list names and IDs. No list administration.
- **list_tasks** scans pages, searches title and description, filters stars and completion and distinguishes missed plans from deadlines. Overdue and upcoming include deadline-only items. Responses omit descriptions. Follow next_cursor for additional pages of 100. A changed result set requires a fresh review.
- **get_task** returns details and the last modification timestamp for a specific ID.
- **change_task** appears only in writer mode. Create, update, complete, reopen or move a single item. Schedule a date, set a timed reminder, specify a separate date-only deadline, change a star or create a basic repeating task. Each change requires a local confirmation and a separate read-back.

Example request body for the optional writer, using synthetic values:

```json
{
  "request": {
    "action": "create",
    "list_name": "Inbox",
    "fields": {
      "title": "Return library book",
      "scheduledDate": "2031-05-20",
      "scheduledTime": "09:00:00",
      "timeZone": "America/Los_Angeles",
      "deadlineDate": "2031-05-22"
    }
  }
}
```

For updates use `action`, `task_id`, `expected_modified` from a fresh get_task and only changed `fields`. A move takes `destination`. Completion and reopening take no fields. Creation can include `repeat` set to daily, weekly, monthly or yearly. The optional adapter intentionally omits delete, restore, attachments, subtask creation, list edits, recurring-series edits and reordering. Use Google Tasks for unsupported operations.

## Why this design

[Google’s hosted MCP](https://developers.google.com/workspace/tasks/reference/mcp) supports [stars, timed reminders and recurrence](https://developers.google.com/workspace/tasks/reference/mcp/tools_list/create_task) beyond the [REST Task resource](https://developers.google.com/workspace/tasks/reference/rest/v1/tasks). [Google’s agent policy](https://developers.google.com/workspace/guides/quota-usage-tiers) also favors Google-hosted tools. A direct connection avoids operating infrastructure. The local adapter is useful when you need narrower tools, explicit verification or separate system consent. Its restrictions apply only on the local path.

Independent project. No affiliation with Google or any assistant provider. Do not post task content, OAuth files, screenshots of consent, credentials or live transcripts in issues.
