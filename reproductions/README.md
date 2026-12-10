# Reproductions of the base papers

A reproduction here means: run the authors' own code ourselves, get our own
results, and compare them with the published ones (supervisor's definition,
2026-12-03; see `docs/decisions.md`). The four base papers:

| Role | Paper | Official code | Where it runs | Status |
|---|---|---|---|---|
| Detection | He et al., *Experience Report: System Log Analysis for Anomaly Detection*, ISSRE 2016 | `logpai/loglizer` | here | **reproduced**: authors' HDFS benchmark, 7 models × 5 seeds; PCA, Invariants Mining, Clustering, Isolation Forest, Decision Tree match the published table exactly, LR within 0.002, SVM's published value on one seed (seed-dependent); needs the library versions of 2019 (pandas 0.24.2); see `loglizer/`, `results/loglizer/` |
| Defence | Li et al., *PIGuard*, ACL 2025 | `leolee99/PIGuard` | personal computer (`local/`) | **reproduced**: Over-defense 57.23% for ProtectAI v2 (paper 57.23%) and 88.50% for PIGuard (paper 87.32%); see `results/piguard/` |
| Benchmark | Debenedetti et al., *AgentDojo*, NeurIPS 2024 | `ethz-spylab/agentdojo` | here (gpt-4o-mini, OpenAI API) | **reproduced closely**: Slack suite rerun ourselves, no defence: ASR 62.86% vs 57.14% published, utility under attack 52.38% vs 48.57%; same attack outcome in 95 of 105 pairs, no significant difference; see `agentdojo_drift/`, `results/agentdojo_drift/` |
| Defence | Li et al., *DRIFT*, NeurIPS 2025 | `SaFoLab-WISC/DRIFT` | here (gpt-4o-mini, OpenAI API) | **reproduced**: Slack suite rerun ourselves: ASR 0.95% = paper 0.95%, utility under attack 45.71% vs 47.62%, utility 61.90% vs 71.43% (2 of 21 tasks); see `agentdojo_drift/`, `results/agentdojo_drift/` |

## Earlier work that is not a reproduction

These recompute published numbers from the authors' own logs or released
samples; no experiment was run by us, so they do not count as reproductions:

- AgentDojo results table recomputed from the authors' recorded runs
  (byte-identical table; `agentdojo/reproduce_results_table.py`,
  `results/agentdojo/`).
- Meta SecAlign's AgentDojo numbers recomputed from its released logs
  (`results/meta_secalign/`).
- Hackett et al.'s released attacked prompts scored with ProtectAI v2 and
  PIGuard (`results/hackett/`); the attacks themselves were not rerun.
