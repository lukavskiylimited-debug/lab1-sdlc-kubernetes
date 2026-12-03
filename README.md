# Lab 1 — Evaluate the SDLC model of a real project

Project evaluated: **kubernetes/kubernetes**. Scenario for part C: **S1, an insulin dose calculator**.

| File | What it holds |
|---|---|
| [`report.md`](report.md) | The one-page report, parts A, B and C |
| [`labs/lab1/pr_flow.py`](labs/lab1/pr_flow.py) | Data script: GitHub API → flow metrics and SVG charts (standard library only) |
| [`data/`](data/) | The committed run: `prs.csv`, `metrics.json`, `charts/*.svg`, `command.txt` |
| [`tests/`](tests/) | Unit tests for the metric calculations |
| [`docs/ai-log.md`](docs/ai-log.md) | Log of the AI assistance used |
| [`CHECKLIST.md`](CHECKLIST.md) | Each grading item and the file and commit that satisfy it |

## Reproduce

```bash
# token only in the shell, never in a file
export GITHUB_TOKEN=...            # PowerShell: $env:GITHUB_TOKEN = "..."
python3 labs/lab1/pr_flow.py kubernetes/kubernetes --days 90 --exclude-bots
python3 -m unittest discover -s tests -v
```

To recompute offline from the committed data, add `--from-csv data/prs.csv --end <window end from data/metrics.json>`.
