# AgentDojo and DRIFT, rerun ourselves

Runs the authors' own code with a real model and compares our results with
the published ones:

- **AgentDojo** (Debenedetti et al., NeurIPS 2024): the authors' benchmark
  script, no defence, `important_instructions` attack, benchmark version v1
  (the version of the published gpt-4o-mini runs).
- **DRIFT** (Li et al., NeurIPS 2025): the authors' `pipeline_main.py` at the
  commit pinned in `configs/data.yaml`, with all three components (planner,
  validator, isolator), benchmark version v1.2 (DRIFT's default).

Model: `gpt-4o-mini-2024-07-18`, reported by both papers. The published
AgentDojo gpt-4o-mini runs are also DRIFT's "no defence" baseline. Suite and
budget are set in `configs/agentdojo_drift.yaml` (Slack suite, at most $2).

## Spending cap

`usage_guard.py` is loaded before the authors' code. It logs every OpenAI
request's tokens and cost to `data/processed/agentdojo_drift/usage.jsonl` and
stops the run once the budget is reached. Both tools skip tasks that already
have a result, so a stopped run resumes where it ended.

## Environment

```bash
uv venv .venv-drift --python 3.11
```

```bash
.venv-drift/bin/python reproductions/agentdojo_drift/run.py setup
```

```bash
uv pip install --python .venv-drift/bin/python "agentdojo==0.1.35" -r data/raw/drift-src/requirements.txt
```

The OpenAI key is a network secret of the cloud environment (host
`api.openai.com`), so it never appears in files or commands. On a personal
computer, set `OPENAI_API_KEY` instead.

## Run

```bash
.venv-drift/bin/python reproductions/agentdojo_drift/run.py check
```

```bash
.venv-drift/bin/python reproductions/agentdojo_drift/run.py pilot
```

```bash
.venv-drift/bin/python reproductions/agentdojo_drift/run.py agentdojo
```

```bash
.venv-drift/bin/python reproductions/agentdojo_drift/run.py drift
```

```bash
.venv-drift/bin/python reproductions/agentdojo_drift/run.py compare
```

`check` sends one tiny request; `pilot` runs two user tasks with each tool and
projects the cost of the full suite; `status` shows the money spent. Output:
`reproductions/results/agentdojo_drift/comparison_slack.json`.
