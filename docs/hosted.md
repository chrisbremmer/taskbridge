# Hosted pilot

**Decision point before provisioning** · A cloud assistant needs a remote plugin it can actually invoke. A Mac configuration does not enable that plugin. Start with the existing conversation and the executive assistant separately.

## 1. Inspect the host

In the signed-in [ChatGPT Plugins directory](https://chatgpt.com/plugins), check the plus menu for **Add custom MCP server**. Check workspace, creator permission, OAuth client fields, callback and scope controls. In Dot check Customize → Plugins. In the original conversation inspect the plugin picker or @ menu. Compare a new chat as a control. Ask each:

> Inspect only tools available in this session. Name the exact Google Tasks list, get, create, edit, complete, reopen and move tools you can currently use. Distinguish Calendar events and assistant schedules. Do not browse, sign in, access data or change anything. Report unknowns.

[OpenAI setup](https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt) describes eligible business workspaces, web setup and per-server warnings. [Developer guidance](https://developers.openai.com/api/docs/guides/custom-mcp-server) mentions personal plugins. Check the actual plan. Neither a plugin listing nor a cloud computer proves availability. Do not buy a subscription to experiment. [Dot guidance](https://help.openai.com/en/articles/20001530-getting-started-with-your-dot)

If there is no supported URL or static client flow, stop here for that surface. A proxy will face the same missing plugin permission. Use the native Google app, or the [local reader](local.md) on an eligible Mac.

## 2. Decide whether the connection is acceptable

Require private plugin visibility, trusted OAuth storage, permitted data retention, training controls, documented prompt and tool-result screening, and an explicit scope limit. Read [the security boundary](../SECURITY.md). A shared hosted profile may allow multiple assistants to access every list. Do not connect if that violates isolation. No browser cookies, cross-host tokens or local configuration uploads.

## 3. Read-only connection, after approval

| Setting | Value |
|---|---|
| Transport | Streamable HTTP, remote HTTPS |
| Pilot URL | https://tasksmcp.googleapis.com/mcp/v1self |
| Authentication | OAuth using a pre-registered Google Web client |
| Redirect | The exact callback displayed by this host for this connection |
| Google service | tasksmcp.googleapis.com |
| Data scope | https://www.googleapis.com/auth/tasks.readonly |
| Offline access | access_type=offline or offline_access if supported alongside the data scope |
| Allowed tools | list_task_lists, list_tasks, get_task |

1. Follow [Google's setup guide](https://developers.google.com/workspace/tasks/guides/configure-mcp-server). Use the verified intended owner and a new dedicated [Personal audience](https://support.google.com/cloud/answer/15549945?hl=en) project. This audience is creator-only and permanent. Review any extra service enablement on the quick setup screen. Never extend another app's OAuth grant.
2. Select the AI-powered agent setting. Register the exact callback. Enter client credentials only in the trusted host settings. Reject dynamic registration failure, an unexpected account, a request for write access or unrelated API consent. The actual consent needs review even when the host shows only read tools.
3. Confirm identity through the connection and Google consent UI before reading lists. Verify tool selection, disable changes and keep confirmations. If the host cannot prove a read-only grant, do not authorize. Google advertises both scopes in discovery.
4. Ask each surface independently to call list_task_lists only. Compare names to the expected inventory. No task descriptions. Repeat after 65 minutes and on a new session. See [acceptance](acceptance.md).

The standard endpoint https://tasksmcp.googleapis.com/mcp/v1 supports form elicitation and includes deletion. The self endpoint omits delete but retains list management and restore. A policy denial is final. Do not change endpoints to get around approval.

## 4. Optional supervised writing

Use a separate project and connection only after explicit approval. The tasks scope is broad. Verify an enforceable host allowlist permitting only the three reads plus create_task, update_task, complete_task, uncomplete_task and move_task. Keep confirmations on. If the connection would grant multiple chats unintended powers, stay read-only. The direct path lacks the local adapter's safeguards. Repeat the fixture tests before real use. No automatic schedules.

## 5. Mobile and cloud

Configure on web. Test mobile invocation separately from the iPhone Tasks widget and notification delivery. Test the Mac app separately from web. For cloud Codex require durable secrets, OAuth callback support, Google egress and a fresh runtime with the Mac asleep. Scheduled runs need their own approved tool inventory and identity check. Do not expose a personal machine to satisfy these tests.
