# Grading checklist — Lab 1 (30 points)

| Item | Pts | "Full points if" | Where it is satisfied | Commit |
|---|---|---|---|---|
| 1.1 Identify the model | 8 | Three answers from official pages, each with a link | `report.md` § A, table rows 1–3 (kubernetes.io/releases, KEP-2572, patch-releases, enhancements README) | 751ce61 |
| | | The model elements named correctly | `report.md` § A, "Model": release train + 4 named elements | 751ce61 |
| 1.2 Check the data | 14 | Command committed | `data/command.txt`, `labs/lab1/pr_flow.py` | 1053c13, 74839db (merged in d9569df) |
| | | Data file committed | `data/prs.csv` (3,840 PRs), `data/metrics.json` | 1053c13 |
| | | Both charts | `data/charts/throughput_weekly.svg`, `data/charts/wip_daily.svg`, embedded in `report.md` § B | 1053c13, 3f6bdaa |
| | | Three observations with numbers | `report.md` § B, observations 1–3 (CV 0.41; p50/p85/p95 4.7/37.3/98.9 d; WIP 1,182 → 1,428) | 3f6bdaa, 592dc62 |
| | | Little's law check names the broken condition | `report.md` § B: L 1,305.6 vs λ·W 997.2 (ratio 1.31); the broken condition is stability (λ_in 25.1 > λ_out 22.4 a day, WIP +246) | 3f6bdaa |
| 1.3 Choose a model | 8 | Risks and five factors fit the scenario | `report.md` § C: R1 wrong dose, R2 clinical rules misunderstood; all five factors assessed for S1 | 0bfea4a |
| | | Explicit elements | `report.md` § C, V-model + 5 numbered elements | 0bfea4a |
| | | A convincing "why not" | `report.md` § C, why not Scrum or a release train, backed by the part B numbers | 0bfea4a |
| | | A measurable check | `report.md` § C: escaped dose-logic defects = 0, plus a 100% hazard-requirement test gate | 0bfea4a |

Process: tests (`python -m unittest discover -s tests`, 5/5 OK) ran before each merge (d9569df, a571587). The AI log is `docs/ai-log.md` (ebd152f). No secrets in the repo: the token is read only from `$GITHUB_TOKEN`.

The final one-page wording of `report.md` (635 words without URLs) is commit 61eb5fc. The commits in the table are where each element first appeared.
