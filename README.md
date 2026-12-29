# Taskbridge

A personal Google Tasks integration kit for MCP hosts. Keep Google Tasks as the only task store. Prefer Google's hosted server whenever the host can enforce your access policy.

## Architecture decision

1. For hosted assistants, verify eligibility, static OAuth, privacy and refresh against Google's own [Tasks MCP](https://developers.google.com/workspace/tasks/guides/configure-mcp-server). No public gateway or Mac tunnel.
2. For local clients needing a narrower tool surface, use an optional stdio adapter over the same Google service. Bind a single verified email, isolate OAuth in the system credential store, default to reads and require explicit write enrollment. No REST fallback.
3. Verify dates, pagination, conflict handling, duplicate prevention and write read-back using synthetic fixtures. Run live checks separately with consent.
4. Document host-specific activation, revocation and honest test status. Unsupported features stay in the Google UI.

Never upload OAuth files, task data or live transcripts here. This independent project is not affiliated with Google or any assistant provider.
