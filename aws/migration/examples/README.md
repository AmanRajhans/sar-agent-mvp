# One fictional Interview turn to a ClueMeister brief

Run from the repository root with Bash, Python 3 and Docker running.
The migration harness targets Linux ARM64. Other hosts need ARM64 emulation.
Builds fetch public dependencies. No credentials or .env file are needed.

```bash
python3 aws/migration/run_agent_local.py --agent interview
bash aws/migration/run_interview_brief.sh > aws/migration/runs/interview-brief.json
python3 -m json.tool aws/migration/runs/interview-brief.json
```

The first command runs the original Redis and HTTP smoke test and leaves the
Interview image for the second command. The latter builds ClueMeister from
Python sources only and runs both agents with fresh Redis on an internal
Docker network. It removes its containers and network on exit. Images remain
cached. Run IDs, timestamps and durations vary.

[Smoke summary](interview-smoke.json) records the original test on PR #1.
[Connection trace](interview-brief.json) retains the original synthetic input,
the full heuristic result, the buffer check, the query, the deterministic brief
and a source excerpt from the clue map. Raw logs stay local.

The runner matches task, session and turn, then waits for an identical Interview
payload in ClueMeister's Redis session list before publishing to `clue.query.raw`.
Briefs cover a session. The runner checks the session and request on the reply
and requires the Alex node to link back to the same session and turn. This
single-turn check does not exercise replay or isolation between multiple users.

The image excludes all graph data and sets `CLUEMEISTER_DISABLE_PROBABILITY_KG=true`.
A complete briefing can still report unavailable verification. No Gemini calls,
probability checks or accelerator inference are involved.

Both commands passed on `6c738ab1bf7b82daf898300a14a4cd13f4e4e4bd`.
The trace comes from that run. The separate baseline smoke summary comes
from `f6ada11117ac760bcd2fa3a84897d0ff703cb292`.

## Limits of this fictional example

Interview splits Pine Trail into two people and finds no place. The brief
repeats those labels and lists no search area. Its six “facts” include
generated event labels. Neither the count nor the percentages represent
independent corroboration. The deterministic text uses the existing
`llm_summary` field. It lacks inline citations, although the clue map links
Alex to the first section. Do not use this output for SAR decisions.
