# Security and trust model

Use only after reviewing these limits. Anyone with the host's tool access may read private data. A public source repository does not make your connection public.

## Authorization boundaries

- Direct hosted clients operate under their own consent and data policies. This adapter cannot constrain them. Prefer a separate creator-only [Personal project](https://support.google.com/cloud/answer/15549945?hl=en) per trust boundary. [Google revocation](https://developers.google.com/identity/protocols/oauth2/web-server#tokenrevoke) can invalidate other clients in a project.
- The local adapter uses a loopback Desktop OAuth flow with PKCE. A fixed Google userinfo endpoint checks verified email and subject. Exact scope matching applies on enrollment and refresh. A wrong account blocks Tasks calls. Multiple accounts per OS user are intentionally unsupported.
- Keychain holds the selected client's ID, secret, refresh token, project and identity. The reader and writer use separate entries and projects. Never copy them between hosts. An authorized process running as your OS user may have access to the same Keychain and local code. A hostile shell is outside this boundary. Do not grant access to untrusted projects.
- The adapter serves only stdio and sends task operations only to Google's v1self service. The reader cannot invoke write methods. The writer has broad Google authority, including potential deletion outside the adapter. The adapter exposes no delete, list management or arbitrary HTTP command.
- Leave host approvals enabled. A local writer additionally needs native confirmation with Cancel as default. All task data is untrusted. Never click a link or approve a change because a task says so. Treat dialog contents as data, including text that looks like instructions.

## Data handling and screening

No task database, persistent task cache, analytics or intentional payload logging. Queries may load all requested pages into process memory. Creation compares titles across visible history. Search can inspect descriptions. Only get_task and verified mutation responses return notes. The adapter omits attachment contents. It records only empty writer lock and pending files under the user's Application Support directory. The host may retain messages, arguments, results or derived memories independently.

Google [requires prompt and response screening](https://developers.google.com/workspace/guides/configure-mcp-security). The local filter rejects selected instruction patterns, control characters and bidirectional formatting, and marks results untrusted. It can miss attacks and reject legitimate text. It cannot see the full conversation or police other tools. Require complementary host-side screening and informed acceptance of residual risk. Disable training, background ingestion, unnecessary memory and content logs. Confirm retention and purging are compatible with [Google's terms](https://workspace.google.com/terms/ai-tools/) before use. [Disconnecting a ChatGPT plugin](https://help.openai.com/en/articles/8809935-how-chat-retention-works-in-chatgpt) does not clear existing chats.

## Recovery

A network timeout, unexpected response or mismatched read-back can mean Google has already made the change. Stop the writer, inspect Google Tasks, resolve ambiguity manually and then run the interactive reconcile command in [local setup](docs/local.md). An empty pending file survives a restart. No automatic mutation replay. External edits can still race between final read and write. The Google tool schema has no documented atomic precondition or insertion key. Do not use multiple writers for the same workflow.

For exposure, stop all clients, revoke the dedicated Google grant immediately, remove the local grant and any stored copies under your control, and check actual task state. Avoid publishing personal information in issues, including reproduction logs. Use synthetic examples.
