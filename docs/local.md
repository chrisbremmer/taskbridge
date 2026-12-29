# Local reader and supervised writer

This optional adapter uses macOS Keychain, Python 3.11+, uv and an MCP stdio client. The offline demo works without Keychain. No listener stays open. Google sign-in briefly uses a loopback callback. Never run enrollment inside a chat or paste the callback URL into a conversation.

## Reader

1. Review [security](../SECURITY.md). Use a trusted personal OS user. Create a dedicated Google Personal project using the intended owner and enable the Tasks MCP API. Register a **Desktop app** client marked for AI-powered agents. Follow [Google's instructions](https://developers.google.com/workspace/tasks/guides/configure-mcp-server). Keep its downloaded JSON outside this repository, readable only by you.
2. In a private terminal at the checkout, substitute the absolute path. Supply the exact expected Google address at the hidden terminal prompt. Confirm the account and read-only consent in the browser.

```sh
uv sync --locked
.venv/bin/python -m taskbridge login /absolute/private/desktop-client.json
.venv/bin/python -m taskbridge check
```

The reader requests tasks.readonly, openid and userinfo.email. Identity scopes allow a verified account comparison on enrollment and refresh. No Gmail, Calendar, Contacts or Drive access is required. If verification fails, inspect the Google grant and revoke any unintended consent. A successful check prints only the list count.

3. Start with a **session-only** Codex invocation from the checkout. Use demo instead of serve before enrollment. Check /mcp and start by asking for list names.

```sh
codex -c 'mcp_servers.taskbridge.command="uv"' \
  -c "mcp_servers.taskbridge.args=[\"run\",\"--directory\",\"$PWD\",\"--frozen\",\"--offline\",\"python\",\"-m\",\"taskbridge\",\"serve\"]"
```

For Claude Code, in a private session use the following inline config with absolute paths. This example assumes a trusted path without double quotes. Avoid adding personal tools to a shared repository.

```sh
claude --mcp-config "{\"mcpServers\":{\"taskbridge\":{\"command\":\"uv\",\"args\":[\"run\",\"--directory\",\"$PWD\",\"--frozen\",\"--offline\",\"python\",\"-m\",\"taskbridge\",\"serve\"]}}}"
```

Host sandboxing can prevent Keychain or network access. Keep host permissions narrow and stop on denial. No global edits required. Use one approved host per OS account. Shared OS access is not credential isolation.

## Writer, separately authorized

Use a different Personal project and Desktop client for the **same** owner. Never authorize full Tasks access as a workaround for broken read access.

```sh
.venv/bin/python -m taskbridge login --writer /absolute/private/writer-client.json
.venv/bin/python -m taskbridge check --writer
```

Append the separate argument `"--writer"` after `"serve"` in one trusted MCP client only. The adapter locks one local writer, presents the exact operation via a native dialog, and checks state again after consent. Cancel is the default. Long previews are rejected. Never authorize an unexpected dialog. Use `--zone Europe/Paris` after serve to override the default America/Los_Angeles zone. A specific request can override that default.

List changes use Google's default top position for new items or transfers. Existing sibling order is preserved. Tasks with children, assignments or recurrence require extra care. Google can omit parent metadata for completed items. Verify hierarchy in the UI before moving a parent. Use the UI for complex cases.

## Troubleshooting and removal

- No grant or failed refresh → check Personal owner, exact scopes, agent setting, system Keychain access and consent. Keep credentials out of error reports.
- Rejected call → inspect the host policy, endpoint and Google service enablement. Input and vendor errors are deliberately redacted. Do not retry blind writes.
- Unverified → pause, inspect the native Tasks app and reconcile. An empty pending marker survives restarts. After checking actual state, stop the writer and run `.venv/bin/python -m taskbridge reconcile` in a private terminal. This clears only the pause without replaying a request.
- Disconnect → stop all clients, revoke the dedicated connection at [Google Account](https://myaccount.google.com/connections), remove local profiles with the commands below and remove any host-retained data according to policy. Revocation affects other clients in the same project. Removing a local grant alone does not revoke Google access.

```sh
.venv/bin/python -m taskbridge forget
.venv/bin/python -m taskbridge forget --writer
```

Run only for enrolled profiles. Verify subsequent checks fail. No task is removed by these commands.
