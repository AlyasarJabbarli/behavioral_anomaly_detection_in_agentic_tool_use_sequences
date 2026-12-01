# Reproductions of the base papers

Current phase of the thesis (decided 2026-11-24, see `docs/decisions.md`):
reproduce the published results of the base papers with the authors' own code,
using free CPU-only resources, and compare reproduced with published numbers.

| Role | Paper | Official code | Where it runs | Status |
|---|---|---|---|---|
| Benchmark | Debenedetti et al., *AgentDojo*, NeurIPS 2024 | `ethz-spylab/agentdojo` | here (recorded runs) | **reproduced exactly**: the authors' `create_results_table.py` gives a table byte-identical to their published `docs/results-table.html`; see `agentdojo/`, `results/agentdojo/` |
| Detection | He et al., *Experience Report: System Log Analysis for Anomaly Detection*, ISSRE 2016 | `logpai/loglizer` | here | **reproduced**: authors' HDFS benchmark, 7 models × 5 seeds; PCA, Invariants Mining, Clustering, Isolation Forest, Decision Tree match the published table exactly, LR within 0.002, SVM's published value on one seed (seed-dependent); needs the library versions of 2019 (pandas 0.24.2); see `loglizer/`, `results/loglizer/` |
| Defence | Chen et al., *Meta SecAlign*, 2025 | `facebookresearch/Meta_SecAlign` | here (its AgentDojo logs are in the recorded runs) | **reproduced closely** for Meta-SecAlign-70B (utility 85.57% vs 84.5%, ASR 2.11% vs 1.9%); undefended baseline's attack logs incomplete (797 of 949); see `results/meta_secalign/` |
| Defence | Li et al., *PIGuard*, ACL 2025 | `leolee99/PIGuard` | personal computer (`local/`) | **reproduced**: Over-defense 57.23% for ProtectAI v2 (paper 57.23%) and 88.50% for PIGuard (paper 87.32%); see `results/piguard/` |
| Attack | Hackett et al., *Bypassing Prompt Injection and Jailbreak Detection in LLM Guardrails*, LLMSec 2025 | none public; released dataset | personal computer (`local/`) | **reproduced** (character injection vs ProtectAI v2: all 11 table values within 0.03 points, average 20.26% = paper); adversarial-ML samples only as transfer results; PIGuard added as an extension; see `results/hackett/` |

Not reproducible with free CPU resources (documented, replaced above):
Forrest et al. 1996 (data no longer online), Zhan et al. 2025 (GPU attacks on
8B models, no released logs), CaMeL 2025 (paid model APIs, no released logs).
