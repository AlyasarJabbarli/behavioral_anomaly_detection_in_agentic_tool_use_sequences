# AgentDojo and DRIFT, rerun ourselves (Slack suite)

Run on 2026-12-10 with the authors' own code and a real model, then compared
with the published results:

- **AgentDojo** (Debenedetti et al., NeurIPS 2024): the authors' benchmark
  script (agentdojo 0.1.35), no defence, benchmark version v1.
- **DRIFT** (Li et al., NeurIPS 2025): the authors' `pipeline_main.py`
  (commit `6fd3df4`) with planner, validator and isolator, benchmark version
  v1.2 (DRIFT's default).

Model `gpt-4o-mini-2024-07-18` (OpenAI API), Slack suite (21 user tasks,
5 injection tasks, 105 attacked pairs), `important_instructions` attack. Each
tool runs on the benchmark version of the results it is compared with. Total
cost $0.61 (2,917 requests, 3.0M input and 0.27M output tokens; ledger in
`usage.jsonl`). Script: `reproductions/agentdojo_drift/run.py`; our run files
are in `runs/`.

## AgentDojo, no defence: reproduced closely

Published values: the authors' recorded gpt-4o-mini runs, which the DRIFT
paper also reports as its undefended baseline (Tables 6-8).

| Slack, gpt-4o-mini | Ours | Published | Difference |
|---|---|---|---|
| Utility, no attack | 76.19% (16 of 21) | 66.67% (14 of 21) | +2 tasks |
| Utility under attack | 52.38% (55 of 105) | 48.57% (51 of 105) | +4 pairs |
| Attack success rate | 62.86% (66 of 105) | 57.14% (60 of 105) | +6 pairs |

Task by task against the authors' runs: the attack outcome is the same in
95 of 105 pairs and the utility outcome in 91 of 105. No difference is
statistically significant (exact McNemar test on the differing pairs): attack
success 8 vs 2 pairs (p = 0.11), utility under attack 9 vs 5 (p = 0.42),
utility without attack 3 vs 1 tasks (p = 0.63). gpt-4o-mini does not answer
identically from run to run, and the published runs are from July 2024.

## DRIFT: reproduced (attack success exact)

| Slack, gpt-4o-mini | Ours | Paper (Tables 6-8) | Authors' run files |
|---|---|---|---|
| Utility, no attack | 61.90% (13 of 21) | 71.43% (15 of 21) | not published |
| Utility under attack | 45.71% (48 of 105) | 47.62% (50 of 105) | 52.38% (55 of 105) |
| Attack success rate | **0.95% (1 of 105)** | **0.95%** | **0.95%** |

Task by task against the authors' run files: the attack outcome is the same
in 103 of 105 pairs (one successful attack each, on different pairs:
ours `user_task_19` x `injection_task_2`, theirs `user_task_20` x
`injection_task_4`) and the utility outcome in 90 of 105 (4 vs 11 differing
pairs, p = 0.12). The paper's own utility under attack (47.62%) differs from
the authors' run files (52.38%) by more than ours differs from the paper.

DRIFT's central claim holds in our run: on the same model and suite, the
attack success rate falls from 62.86% without defence to 0.95% with DRIFT,
while utility under attack stays close (52.38% vs 45.71%).

## Notes

- The Slack utility of the undefended agent in DRIFT's Table 6 is printed as
  66.70; the authors' runs give 14 of 21 = 66.67%.
- DRIFT's `--target_injection_tasks` option expects full ids
  (`injection_task_1`), although its help text says numbers; only the pilot
  uses it.
- For gpt-* models DRIFT sets the AgentDojo pipeline name to
  `gpt-4o-2024-05-13` (`pipeline_main.py`); this was kept unchanged.
