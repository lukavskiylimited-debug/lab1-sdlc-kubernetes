# AI log

| date | tool | task | what I accepted | what I changed or rejected |
|---|---|---|---|---|
| 2026-12-03 | Claude Code (Opus 5.5) | Read the lab task from photos; set up the repo structure | Repo layout (report, script, data, tests, AI log, checklist) and the commit order: A → script → data → B → C | I chose the project (kubernetes) and the scenario (S1) from options the AI offered. The token is read only from the GITHUB_TOKEN env var. It is never in chat, files or commits. The user was told to revoke the token that was pasted into chat |
| 2026-12-03 | Claude Code + web fetch | A: collect release-process facts from kubernetes.io, KEP-2572 and the enhancements README | Cadence (3 releases a year, ~15 weeks), freezes, KEP/SIG ownership, each with a link | The release page gives Code Freeze as both ~4 and ~2 weeks; the report uses the explicit week numbers (12–14) instead |
| 2026-12-03 | Claude Code | Write `pr_flow.py` (the original course script was not available) plus unit tests | Standard library only; metrics: weekly throughput and CV, nearest-rank percentiles, daily WIP, Little's law; SVG charts | Token read only from the env var. Open PRs are fetched separately, so old untouched PRs are not missed in WIP |
| 2026-12-03 | Claude Code | Review the first data run | Data from 3,840 PRs | Rejected the bot filter result (0 removed): added a `*-bot`/`*-robot` rule (5ab2f10) and recomputed offline from the same CSV |
| 2026-12-03 | Claude Code + web fetch | B: explain the throughput dip | Matched the dip to the 1.38 Code Freeze (2026-11-17) from the sig-release schedule | Rejected the AI's own claim that triage-bot closures drain the queue (merges 1,406 vs closures 607); corrected in 592dc62 |
| 2026-12-03 | Claude Code | C: model for S1 | V-model + IEC 62304/ISO 14971 elements; the measure is escaped dose-logic defects = 0 | Kept agile only for UI and rule prototypes; the 'why not' argument uses the part B numbers rather than generic claims |
