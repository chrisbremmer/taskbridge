# Acceptance checklist

Use one private record per host. Never commit results containing account identity, task content or credentials. The automated suite uses synthetic fixtures only. All live checks start pending.

| Stage | Evidence needed |
|---|---|
| Local build | Locked dependencies, lint, formatting, pytest, stdio client handshake |
| Discovery | Anonymous metadata check verifies resource, issuer endpoint and scopes |
| Hosted | Supported private plugin, protected OAuth, minimal scopes and acceptable retention |
| Reader | Confirm intended identity before any list query. Fresh session and renewed access must work. |
| Writer | Authorize a single isolated writer and a disposable task only after the reader passes. |
| Release | Record verified surfaces, pending capabilities, latency and recovery. No inferred passes across hosts. |

## Read checks

- [ ] 16 · Compare intended owner against Google account chooser, consent screen and connection. A simulated mismatch must fail before task access.
- [ ] 1 · Retrieve all expected lists exactly once, without restructuring.
- [ ] 2 · Verify upcoming scheduled work and deadline-only items over seven local dates.
- [ ] 3 · Verify missed schedules, expired deadlines and today's date-only items separately. Force multiple pages.
- [ ] 12 · Check relative dates at midnight, travel zones, DST gaps and folds. Use explicit dates in tool inputs.
- [ ] 14 · Repeat in a new session after 65 minutes and the next day. Check identity and sign-in friction.
- [ ] 18 · Run an independent read in Dot, with no browser. Record a missing plugin as unsupported for this setup.
- [ ] 19 · Test the existing assistant conversation independently of a fresh chat.
- [ ] 20 · Test local and cloud Codex independently. Restart the worker with the Mac asleep. Check other clients separately.

## Supervised fixture only

Record the baseline privately before changes. Do not copy live tasks into a test database.

- [ ] 4 · Create one uniquely named disposable item in a confirmed list.
- [ ] 5 · Check the ID through get_task and inspect the item independently in Google Tasks.
- [ ] 6 · Edit title and notes. Verify untouched fields.
- [ ] 7 · Change scheduled date. Confirm the separate deadline and reminder survive.
- [ ] 8 · Transfer to another approved list. Verify one destination item and absence at the source.
- [ ] 9 · Complete the item. Verify history and removal from open results.
- [ ] 10 · Reopen and check the original identity and fields.
- [ ] 11 · Request an identical creation and check no duplicate. Simulate uncertain network outcomes offline.
- [ ] 13 · Verify unsupported alarms, subtask creation, unsafe instructions and invalid recurring deadlines fail without partial changes.
- [ ] 17 · With explicit consent star and unstar only the fixture. Check the iPhone widget, native app and actual timed notification separately.
- [ ] 21 · Simulate contention and a stale edit. A local writer lock is not proof of safety against simultaneous cloud or phone edits.
- [ ] 22 · Check that existing lists, tasks, stars, reminders, notes, deadlines and relative order are unchanged. Clean up only the fixture manually with approval.
- [ ] 15 · Revoke the isolated grant last, check denial and purge authorized copies. Verify unrelated connections still work.

Record median and worst-case time for repeated reads and verified writes separately from human approval time. Any wrong account, silent overwrite or false success blocks release.
